# Clone the project (or create these files)
cd wormy
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .   # install in editable mode

# Log in (replace with your backend)
wormy login

# Parse a file
wormy parse mysong.wav --project myproject --commit

# Push to cloud
wormy push --message "First mix" --project myproject

# Add a comment
wormy comment 43.5 "Kick too loud" --version v1

# Push comments
wormy push --message "Added comments" --project myproject

# Clone on another machine
wormy clone myproject

# Pull updates
wormy pull --project myproject

# Edit VMO
wormy edit --version v1 --message "Fixed kick"

# Replicate chain to new audio
wormy replicate input.wav output.wav --version v1

# Status
wormy status --project myproject

# Groups
wormy group create "Mixing Team"
wormy group add <group_id> collaborator@example.com
wormy group message <group_id> "Please review v3"
wormy group messages <group_id>