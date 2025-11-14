"""
Skill selection logic for automatic CFD skill activation.

This module analyzes user queries and automatically activates the appropriate
CFD skill based on detected physics and solver requirements.
"""

import re
from typing import Optional, Tuple
from .tools.skill_registry import get_skill


class SkillSelector:
    """Analyzes queries and selects appropriate CFD skills."""

    # DeepFlame triggers - combustion and reacting flows
    DEEPFLAME_KEYWORDS = {
        'combustion', 'flame', 'reacting', 'chemistry', 'fuel', 'ignition',
        'species', 'burning', 'deflagration', 'detonation', 'premixed',
        'diffusion', 'turbulent flame', 'laminar flame', 'autoignition',
        'chemical kinetics', 'reaction rate', 'heat release', 'adiabatic flame',
        'equivalence ratio', 'fuel-air mixture', 'combustion chamber',
        'burner', 'gas turbine', 'internal combustion', 'engine combustion',
        'spray combustion', 'droplet combustion', 'vaporization'
    }

    # OpenFOAM triggers - non-reacting flows and general CFD
    OPENFOAM_KEYWORDS = {
        'incompressible', 'non-reacting', 'heat transfer', 'natural convection',
        'forced convection', 'buoyancy', 'thermal', 'temperature', 'conduction',
        'radiation', 'multiphase', 'two-phase', 'free surface', 'interface',
        'cavitation', 'boiling', 'condensation', 'particle', 'lagrangian',
        'eulerian', 'volume of fluid', 'vof', 'level set', 'phase change',
        'turbulence', 'rans', 'les', 'dns', 'boundary layer', 'separation',
        'wake', 'shear flow', 'mixing', 'diffusion', 'advection', 'convection',
        'pressure gradient', 'velocity field', 'streamlines', 'pathlines',
        'streaklines', 'vorticity', 'circulation', 'potential flow',
        'viscous flow', 'inviscid flow', 'laminar', 'transitional'
    }

    # Explicit solver triggers
    SOLVER_TRIGGERS = {
        'deepflame': {
            'dflowmachfoam', 'dfhighspeedfoam', 'dfsprayfoam', 'df0dfoam',
            'deepflame', 'df'
        },
        'openfoam': {
            'simplefoam', 'pimplefoam', 'icofoam', 'sonicfoam', 'rhopimplefoam',
            'rhosimplefoam', 'buoyantpimplefoam', 'buoyantsimplefoam',
            'interfoam', 'multiphaseinterfoam', 'cavitatingfoam',
            'compressibleinterfoam', 'driftfluxfoam', 'twophaseeulerfoam',
            'openfoam', 'foam'
        }
    }

    @classmethod
    def select_skill_for_query(cls, query: str) -> Optional[str]:
        """
        Analyze a user query and determine which CFD skill to activate.

        Args:
            query: The user's query string

        Returns:
            Skill name to activate, or None if no specific skill needed
        """
        query_lower = query.lower().strip()

        # Check for explicit solver mentions first
        explicit_skill = cls._check_explicit_solvers(query_lower)
        if explicit_skill:
            return explicit_skill

        # Check for physics-based keywords
        physics_skill = cls._analyze_physics_keywords(query_lower)
        if physics_skill:
            return physics_skill

        # Default to OpenFOAM for general CFD queries
        if cls._is_cfd_query(query_lower):
            return 'openfoam_setup'

        return None

    @classmethod
    def _check_explicit_solvers(cls, query: str) -> Optional[str]:
        """Check for explicit mentions of specific solvers."""
        for skill, solvers in cls.SOLVER_TRIGGERS.items():
            for solver in solvers:
                if solver in query:
                    return f"{skill}_setup"

        return None

    @classmethod
    def _analyze_physics_keywords(cls, query: str) -> Optional[str]:
        """Analyze query for physics-based keywords."""
        # Count keyword matches
        deepflame_score = sum(1 for keyword in cls.DEEPFLAME_KEYWORDS
                             if keyword in query)
        openfoam_score = sum(1 for keyword in cls.OPENFOAM_KEYWORDS
                            if keyword in query)

        # Strong preference for combustion
        if deepflame_score > 0:
            return 'deepflame_setup'

        # General CFD gets OpenFOAM
        if openfoam_score > 0 or cls._is_cfd_query(query):
            return 'openfoam_setup'

        return None

    @classmethod
    def _is_cfd_query(cls, query: str) -> bool:
        """Determine if query is related to CFD/computational fluid dynamics."""
        cfd_indicators = [
            'cfd', 'computational fluid', 'fluid dynamics', 'simulation',
            'solver', 'mesh', 'boundary condition', 'turbulence model',
            'navier-stokes', 'finite volume', 'finite element',
            'flow simulation', 'aerodynamics', 'hydrodynamics',
            'heat transfer', 'mass transfer', 'momentum', 'continuity',
            'pressure', 'velocity', 'temperature', 'density'
        ]

        return any(indicator in query for indicator in cfd_indicators)

    @classmethod
    def get_skill_recommendation(cls, query: str) -> Tuple[Optional[str], str]:
        """
        Get skill recommendation with explanation.

        Returns:
            Tuple of (skill_name, explanation)
        """
        skill = cls.select_skill_for_query(query)

        if skill == 'deepflame_setup':
            explanation = "Detected combustion/reacting flow physics - activating DeepFlame skill"
        elif skill == 'openfoam_setup':
            explanation = "Detected general CFD physics - activating OpenFOAM skill"
        else:
            explanation = "No specific CFD skill needed for this query"

        return skill, explanation


# Convenience function
def select_skill_for_query(query: str) -> Optional[str]:
    """Convenience function for skill selection."""
    return SkillSelector.select_skill_for_query(query)