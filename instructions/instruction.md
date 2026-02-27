# 📋 General Migration Instructions

This file contains general migration commands for repository upgrades.
Commands are extracted from fenced code blocks (```bash or ```shell).

## Available Placeholders
- `{repo_name}` - Repository name
- `{repo_url}` - Full GitHub URL
- `{owner}` - Repository owner
- `{branch_name}` - Migration branch name (migrate_timestamp)
- `{timestamp}` - Current timestamp
- `{local_path}` - Local clone path

---

## Step 1: Run Copilot Agent with Migration Prompt

```bash
"c:\Users\navee\Downloads\copilot-win32-x64\copilot.exe" -p "Analyze and upgrade this project" --allow-all-tools --allow-all-paths --model claude-sonnet-4.5
```

## Step 2: Maven Clean Build

```bash
mvn clean install -DskipTests
```

## Step 3: Commit Migration Changes

```bash
git add .
```

```bash
git diff --staged --quiet || git commit -m "Migration upgrade - {repo_name} on {timestamp}"
```

## Step 4: Push Changes to Migration Branch

```bash
git push origin {branch_name}
```

## Step 5: Create Pull Request

```bash
gh pr create --title "Migration: {repo_name} - {branch_name}" --body "Automated migration upgrade performed on {timestamp}" --base main --head {branch_name}
```

---

## Notes
- Branch `{branch_name}` is automatically created before these commands run
- GitHub Copilot CLI runs with Claude Sonnet 4.5 model
- Maven build runs after Copilot suggestions are applied
- Pull Request is automatically created at the end
- Each fenced code block will be executed sequentially
- Commands run in the cloned repository directory
