# DeepFlame Agent Authentication

The `df-agent auth` commands allow you to configure different LLM providers for the DeepFlame Agent.

## Supported Providers

- **DeepSeek**: Requires API key
- **Azure OpenAI**: Requires API key, endpoint URL, deployment name, and API version

## Commands

### `df-agent auth login`
Interactive setup for a new provider. Choose from available providers and enter required credentials.

```bash
df-agent auth login
```

### `df-agent auth list`
List all configured providers.

```bash
df-agent auth list
```

### `df-agent auth status`
Show current authentication status and configured providers.

```bash
df-agent auth status
```

### `df-agent auth remove <provider>`
Remove credentials for a specific provider.

```bash
df-agent auth remove deepseek
```

## Security

- API keys are stored securely in `~/.df-agent/credentials.yaml`
- Password fields are hidden during input
- Credentials are validated before storage
- Files have restricted permissions (0o600)

## Configuration

After successful authentication, the `config.yaml` file is automatically updated to use the new provider. The agent will use the configured provider for all subsequent interactions.

## Example Usage

```bash
# Set up DeepSeek
df-agent auth login
# Select 1 for DeepSeek, enter API key

# Check status
df-agent auth status

# Switch to Azure OpenAI
df-agent auth login
# Select 2 for Azure OpenAI, enter all required fields

# List configured providers
df-agent auth list

# Remove a provider
df-agent auth remove deepseek
```</content>
</xai:function_call"><xai:function_call name="run">
<parameter name="command">cd /home/xk/Software/8_df_agent/dflagentic && python -m pytest tests/ --tb=short -q