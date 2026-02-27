# ☕ Java 17 Upgrade Migration Instructions

This file contains commands to execute during Java 17 upgrade migration.
Commands are extracted from fenced code blocks (```bash or ```shell).

## Available Placeholders
- `{repo_name}` - Repository name
- `{repo_url}` - Full GitHub URL
- `{owner}` - Repository owner
- `{branch_name}` - Migration branch name (migrate_timestamp)
- `{timestamp}` - Current timestamp
- `{local_path}` - Local clone path

---

## Step 1: Verify Java 17 Version

```bash
java -version
```

## Step 2: Check Maven Version

```bash
mvn --version
```

## Step 3: Run Copilot Agent for Java 17 Upgrade

```bash
"c:\Users\navee\Downloads\copilot-win32-x64\copilot.exe" -p "Upgrade this Java project to Java 17. Update pom.xml maven-compiler-plugin to use source and target version 17. Fix any deprecated APIs and modernize the code. Update Spring Boot and other dependencies if needed for Java 17 compatibility." --allow-all-tools --allow-all-paths --model claude-sonnet-4.5
```

## Step 4: Run Maven Clean Build with Java 17

```bash
mvn clean install -DskipTests
```

## Step 5: Commit Java 17 Upgrade Changes

```bash
git add .
```

```bash
git diff --staged --quiet || git commit -m "Java 17 Upgrade - {repo_name} on {timestamp}"
```

## Step 6: Push Changes to Migration Branch

```bash
git push origin {branch_name}
```

## Step 7: Create Pull Request for Java 17 Upgrade

```bash
gh pr create --title "Java 17 Upgrade: {repo_name}" --body "Automated Java 17 upgrade performed on {timestamp}. Changes include:\n- Updated Java version to 17\n- Maven build configuration updated\n- Fixed deprecated APIs" --base main --head {branch_name}
```

---

## Notes
- Branch `{branch_name}` is automatically created from main before these commands run
- Ensure Java 17 is installed and configured as JAVA_HOME
- Copilot agent opens - use it to analyze and make upgrade changes
- Close Copilot when done to continue the migration
- Maven build verifies the upgrade was successful
- Pull Request is automatically created at the end
- Each fenced code block will be executed sequentially
- Commands run in the cloned repository directory
