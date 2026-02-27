# Agent Instructions

## Project Context

TransformX is a Streamlit-based migration automation tool that helps developers upgrade and transform GitHub repositories through automated workflows.

## Workflow Automation Rules

### Three-Step Automated Workflow

When user requests migration workflow:

1. **Clone & Checkout**
   - Accept: repository URL, GitHub token, instruction file
   - Execute: `git clone` with token authentication
   - Create: timestamped migration branch (migrate_YYYYMMDD_HHMMSS)
   - Validate: clone successful, branch created
   - Stop if fails

2. **Execute Migration Instructions**
   - Parse: instruction markdown file for bash commands
   - Replace: placeholders with actual values
   - Execute: each command sequentially in repo directory
   - Log: all command outputs
   - Continue on non-critical failures

3. **Commit & Push**
   - Stage: `git add .`
   - Commit: use migration-specific commit message
   - Push: `git push origin {branch_name}`
   - Return: migration status and logs to user

## Instruction File Standards

- **Location**: `instructions/` folder
- **Format**: Markdown (.md)
- **Commands**: Inside fenced code blocks (```bash or ```shell)
- **Placeholders**: 
  - `{repo_name}` - Repository name
  - `{repo_url}` - Full GitHub URL
  - `{owner}` - Repository owner
  - `{branch_name}` - Migration branch
  - `{timestamp}` - Current timestamp
  - `{local_path}` - Local clone path

## Supported Migration Types

- **Java 17 Upgrade**: Update Java version, rebuild with Maven
- **General Migration**: Custom commands from instruction files
- **Dependency Updates**: Package and library upgrades

## Git & GitHub Standards

- **Branch Naming**: migrate_YYYYMMDD_HHMMSS
- **Commit Format**: `<Migration Type> - <repo_name> on <timestamp>`
- **Authentication**: Token-based via GITHUB_TOKEN env variable
- **Clone Path**: repos/{repo_name}/{branch_name}

## Development Practices

- Always verify GitHub token before migration
- Parse instruction files before execution
- Execute commands with proper working directory
- Capture and display all command outputs
- Handle command timeouts (300 second limit)

## Error Recovery

- If clone fails: show error, check token permissions
- If command fails: log error, continue with next command
- If push fails: verify remote access, check branch protection
- Display full migration log on completion

## Security & Safety

- Never display GitHub token in logs
- Mask token in command outputs
- Store token in .env file only
- Don't commit .env file to repository
- Validate repository URLs before cloning

## UI Components

- **Repository List**: Display available repos with migrate buttons
- **Instruction Selector**: Dropdown for migration templates
- **Preview Button**: Show commands before execution
- **Migration Log**: Expandable output display
- **Bulk Actions**: Migrate all, reset status, clear logs

## Behavioral Guidelines

- Show progress during long operations
- Display step-by-step status updates
- Provide clear success/failure indicators
- Allow log inspection after completion
- Support multiple concurrent migrations
