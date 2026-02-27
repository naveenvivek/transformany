import streamlit as st
import pandas as pd
import subprocess
import os
import re
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get GitHub token from environment
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

st.set_page_config(page_title="TransformX",
                   page_icon="🔄", layout="wide")

st.title("🔄 TransformX")

st.header("GitHub Repositories")
st.write("Select repositories to migrate.")

# Initialize session state for tracking migration status
if "migration_status" not in st.session_state:
    st.session_state.migration_status = {}

if "migration_output" not in st.session_state:
    st.session_state.migration_output = {}

if "migration_steps" not in st.session_state:
    st.session_state.migration_steps = {}

# Base paths
REPOS_DIR = Path(os.getenv("REPOS_DIR", "./repos"))
INSTRUCTIONS_DIR = Path(os.getenv("INSTRUCTIONS_DIR", "./instructions"))

# Ensure directories exist
REPOS_DIR.mkdir(exist_ok=True)
INSTRUCTIONS_DIR.mkdir(exist_ok=True)


def get_instruction_files() -> list[str]:
    """Get list of instruction files from instructions folder."""
    if not INSTRUCTIONS_DIR.exists():
        return []
    return [f.name for f in INSTRUCTIONS_DIR.glob("*.md")]


def parse_instructions(file_path: Path) -> list[str]:
    """Parse markdown file and extract commands from fenced code blocks."""
    if not file_path.exists():
        return []

    content = file_path.read_text(encoding='utf-8')
    # Match fenced code blocks with bash, shell, or no language specified
    pattern = r'```(?:bash|shell|sh)?\n(.*?)```'
    matches = re.findall(pattern, content, re.DOTALL)

    commands = []
    for match in matches:
        # Split by newlines and filter empty lines
        cmds = [cmd.strip()
                for cmd in match.strip().split('\n') if cmd.strip()]
        commands.extend(cmds)

    return commands


def run_command(cmd: str, cwd: str = None) -> tuple[bool, str]:
    """Run a single command and return (success, output)."""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
            cwd=cwd
        )
        output = f"$ {cmd}\n"
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += result.stderr
        success = result.returncode == 0
        return success, output
    except subprocess.TimeoutExpired:
        return False, f"$ {cmd}\nCommand timed out after 300 seconds"
    except Exception as e:
        return False, f"$ {cmd}\nError: {str(e)}"


def create_migration_batch(repo: dict, github_token: str, instruction_file: str, placeholders: dict) -> str:
    """Create batch script content for Command Prompt execution."""
    repo_name = placeholders['repo_name']
    branch_name = placeholders['branch_name']
    timestamp = placeholders['timestamp']
    local_path = placeholders['local_path']
    owner = repo['owner']
    repo_url = repo['url']

    # Build authenticated URL
    auth_url = repo_url.replace(
        "https://github.com/", f"https://{github_token}@github.com/")
    if not auth_url.endswith(".git"):
        auth_url += ".git"

    batch_content = f'''@echo off
title TransformX Migration - {repo_name}
color 0A

echo.
echo ============================================================
echo   TransformX Migration Started
echo   Repository: {repo_name}
echo   Branch: {branch_name}
echo   Timestamp: {timestamp}
echo ============================================================
echo.

echo [STEP 1] Creating branch folder...
if exist "{local_path}" (
    echo Removing existing folder: {local_path}
    rmdir /s /q "{local_path}"
)
if not exist "{local_path}" mkdir "{local_path}"

echo [STEP 2] Cloning repository...
git clone {auth_url} "{local_path}"
if errorlevel 1 (
    echo [ERROR] Clone failed! Check your GitHub token.
    pause
    exit /b 1
)

cd /d "{local_path}"
echo Current directory: %CD%
echo.

echo [STEP 3] Creating migration branch: {branch_name}
git checkout -b {branch_name}
if errorlevel 1 (
    echo [WARNING] Branch creation had issues, continuing...
)

echo [STEP 4] Pushing branch to origin...
git push -u origin {branch_name}
echo.

echo ============================================================
echo   Running GitHub Copilot CLI (Claude Sonnet 4.5)
echo ============================================================
echo.

'''

    # Get instruction commands
    instruction_path = INSTRUCTIONS_DIR / instruction_file
    commands = parse_instructions(instruction_path)

    batch_content += f'''
echo ============================================================
echo   Executing Migration Instructions ({len(commands)} commands)
echo ============================================================
echo.
echo [DEBUG] Starting command execution loop...
'''

    for i, cmd in enumerate(commands, 1):
        # Replace placeholders
        for key, value in placeholders.items():
            cmd = cmd.replace(f"{{{key}}}", value)

        # Escape special characters for batch
        display_cmd = cmd.replace('%', '%%')
        # Shorten display to avoid line wrapping issues
        short_display = display_cmd[:60] + \
            "..." if len(display_cmd) > 60 else display_cmd

        batch_content += f'echo [DEBUG] ========== Processing Command {i}/{len(commands)} ==========\n'
        batch_content += f'echo.\n'
        batch_content += f'echo [Command {i}/{len(commands)}] {short_display}\n'
        batch_content += f'echo ------------------------------------------------------------\n'

        # Force batch to continue after each command using call
        if '.exe' in cmd.lower():
            batch_content += f'echo [DEBUG] This is an .exe command\n'
            batch_content += f'echo About to run copilot...\n'
            batch_content += f'call {cmd}\n'
            batch_content += f'echo Copilot completed with exit code: %ERRORLEVEL%\n'
        else:
            batch_content += f'echo [DEBUG] This is a regular command\n'
            # Use call to prevent batch exit on certain commands
            batch_content += f'call {cmd}\n'

        batch_content += f'echo [DEBUG] Command {i} completed, errorlevel=%ERRORLEVEL%\n'
        batch_content += f'echo Continuing to next command...\n'

    batch_content += f'''
echo.
echo ============================================================
echo   MIGRATION COMPLETED!
echo ============================================================
echo   Repository: {repo_name}
echo   Branch: {branch_name}
echo   Local Path: {local_path}
echo ============================================================
echo.
echo Check GitHub for your Pull Request!
echo.
pause
'''

    return batch_content


def run_migration(repo: dict, github_token: str, instruction_file: str) -> tuple[bool, str]:
    """
    Run full migration process in Command Prompt:
    1. Create branch folder and clone repo
    2. Open GitHub CLI with Copilot (Sonnet 4.5)
    3. Execute instruction commands
    4. Maven clean build
    5. Raise Pull Request
    """
    repo_name = repo['name']
    repo_url = repo['url']
    owner = repo['owner']

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    branch_name = f"migrate_{timestamp}"
    local_path = REPOS_DIR / repo_name / branch_name

    # Create parent folder structure
    local_path.parent.mkdir(parents=True, exist_ok=True)

    # Prepare placeholders
    placeholders = {
        "repo_name": repo_name,
        "repo_url": repo_url,
        "owner": owner,
        "branch_name": branch_name,
        "timestamp": timestamp,
        "local_path": str(local_path)
    }

    # Create batch script
    batch_content = create_migration_batch(
        repo, github_token, instruction_file, placeholders)

    # Write batch file (with masked token for display)
    display_batch_path = REPOS_DIR / f"_migrate_{repo_name}_log.bat"
    display_batch_path.write_text(batch_content.replace(
        github_token, "****"), encoding='utf-8')

    # Write actual batch file for execution
    exec_batch_path = REPOS_DIR / f"_migrate_{repo_name}.bat"
    exec_batch_path.write_text(batch_content, encoding='utf-8')

    # Open Command Prompt and run the migration
    subprocess.Popen(
        f'start cmd /k "{exec_batch_path}"',
        shell=True,
        cwd=str(REPOS_DIR)
    )

    output_msg = f"""✅ Migration started in Command Prompt!

📁 Branch Folder: {local_path}
🌿 Branch Name: {branch_name}
📋 Instructions: {instruction_file}

The Command Prompt will:
1. 📥 Clone repository into branch folder
2. 🌿 Create migration branch
3. 🤖 Run GitHub Copilot CLI (Claude Sonnet 4.5)
4. ⚙️ Execute migration instructions
5. 🔨 Maven clean build
6. 📤 Push changes
7. 🔀 Create Pull Request

Check the Command Prompt window for progress!"""

    return True, output_msg


# List of repositories
repositories = [
    {"name": "CliTestGitHub", "url": "https://github.com/naveenvivek/CliTestGitHub",
        "owner": "naveenvivek"},
    {"name": "SampleRepo1", "url": "https://github.com/naveenvivek/SampleRepo1",
        "owner": "naveenvvivek"},
    {"name": "SampleRepo2", "url": "https://github.com/naveenvvivek/SampleRepo2",
        "owner": "naveenvvivek"},
]

# Create a dataframe for display
df = pd.DataFrame(repositories)

# Get instruction files
instruction_files = get_instruction_files()

# Display repositories with migrate buttons
st.subheader("📂 Available Repositories")

# Initialize session state for selected instructions per repo
if "repo_instructions" not in st.session_state:
    st.session_state.repo_instructions = {}

for idx, repo in enumerate(repositories):
    repo_key = repo['url']

    col1, col2, col3, col4, col5 = st.columns([2, 1.5, 2.5, 1.5, 1.5])

    with col1:
        st.write(f"**{repo['name']}**")
        st.caption(f"👤 {repo['owner']}")

    with col2:
        st.link_button("🔗 View", repo['url'])

    with col3:
        # Upgrade type dropdown next to each repo
        if instruction_files:
            selected_instruction = st.selectbox(
                "Upgrade Type",
                options=instruction_files,
                format_func=lambda x: "☕ Java 17 Upgrade" if "java" in x.lower(
                ) else x.replace("_", " ").replace(".md", "").title(),
                key=f"instruction_{idx}",
                label_visibility="collapsed"
            )
            st.session_state.repo_instructions[repo_key] = selected_instruction
        else:
            st.warning("No templates")
            selected_instruction = None

    with col4:
        # Preview button
        if selected_instruction:
            with st.popover("👁️ Preview"):
                instruction_path = INSTRUCTIONS_DIR / selected_instruction
                commands = parse_instructions(instruction_path)
                if commands:
                    st.write(f"**Commands ({len(commands)}):**")
                    for cmd in commands[:5]:  # Show first 5
                        st.code(cmd, language="bash")
                    if len(commands) > 5:
                        st.caption(f"...and {len(commands) - 5} more")
                else:
                    st.info("No commands")

    with col5:
        # Check migration status
        if repo_key in st.session_state.migration_status:
            if st.session_state.migration_status[repo_key] == "migrating":
                st.info("⏳ Migrating...")
            elif st.session_state.migration_status[repo_key] == "completed":
                st.success("✅ Done")
            elif st.session_state.migration_status[repo_key] == "failed":
                st.error("❌ Failed")
        else:
            migrate_disabled = not GITHUB_TOKEN or not selected_instruction
            if st.button("🚀 Migrate", key=f"migrate_{idx}", disabled=migrate_disabled):
                st.session_state.migration_status[repo_key] = "migrating"
                st.rerun()

    # If migrating, run the full migration
    if st.session_state.migration_status.get(repo_key) == "migrating":
        repo_instruction = st.session_state.repo_instructions.get(
            repo_key, instruction_files[0] if instruction_files else None)
        if repo_instruction:
            with st.spinner(f"🔄 Running Java 17 Upgrade for {repo['name']}..."):
                st.info(
                    "📥 Cloning → 🌿 Creating branch → ☕ Running Java 17 Upgrade...")

                success, output = run_migration(
                    repo, GITHUB_TOKEN, repo_instruction)

                st.session_state.migration_output[repo_key] = output
                st.session_state.migration_status[repo_key] = "completed" if success else "failed"
                st.rerun()

    # Show output if available
    if repo_key in st.session_state.migration_output:
        with st.expander(f"📋 Migration Log for {repo['name']}", expanded=False):
            st.code(st.session_state.migration_output[repo_key])

    st.divider()

# Check if token is missing
if not GITHUB_TOKEN:
    st.error(
        "❌ GitHub Token not found. Please add GITHUB_TOKEN to your .env file.")

if not instruction_files:
    st.warning(
        "⚠️ No instruction files found. Add .md files to the 'instructions/' folder.")

# Add new repository section
st.subheader("➕ Add New Repository")
with st.form("add_repo_form"):
    new_repo_url = st.text_input(
        "Repository URL", placeholder="https://github.com/username/repository")
    submitted = st.form_submit_button("Add Repository")
    if submitted and new_repo_url:
        st.success(f"Repository added: {new_repo_url}")
        st.info(
            "Note: To persist new repositories, you'll need to add them to the repositories list in the code.")

# Bulk migration
st.subheader("⚡ Bulk Actions")
col1, col2, col3 = st.columns(3)
with col1:
    bulk_disabled = not GITHUB_TOKEN or not instruction_files
    if st.button("🚀 Migrate All", type="primary", disabled=bulk_disabled):
        for repo in repositories:
            st.session_state.migration_status[repo['url']] = "migrating"
        st.rerun()

with col2:
    if st.button("🔄 Reset Status"):
        st.session_state.migration_status = {}
        st.session_state.migration_output = {}
        st.rerun()

with col3:
    if st.button("🗑️ Clear Logs"):
        st.session_state.migration_output = {}
        st.rerun()

# Footer
st.divider()
st.caption("Made with ❤️ using Streamlit | TransformX")
