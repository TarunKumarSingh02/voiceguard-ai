# Submission checklist (complete before your 2 PM IST deadline)

1. Extract the archive, open the `voiceguard-ai` folder in VS Code or a terminal.
2. Install Python 3.13.5 if needed, then run:

   ```bash
   python --version
   python -m src.cli demo
   python -m unittest discover -s tests -v
   python -m src.cli benchmark --count 100000 --seed 42
   ```

3. Edit `SUBMISSION.md`: insert your real name, college, roll number and GitHub repository URL. Review the report and verify all claims. Do not submit placeholders.
4. On GitHub, create a new empty public repository named `voiceguard-ai` (or private with reviewer access). Do not initialize with a README. Run these commands from the project root:

   ```bash
   git init
   git add .
   git commit -m "Implement VoiceGuard safety auditor and tests"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/voiceguard-ai.git
   git rev-parse HEAD
   ```

5. Copy the printed SHA into the Target Commit Hash field in SUBMISSION.md. This refers to the tested code snapshot; a Git commit cannot generally include its own SHA because the hash depends on the file contents. Create a final documentation commit and push:

   ```bash
   git add SUBMISSION.md
   git commit -m "Finalize submission metadata"
   git push -u origin main
   git rev-parse HEAD
   ```

6. Submit the **last** SHA printed by Git (the actual frozen final commit) to the coordinator along with the other required details. Verify the repository URL and reviewer access. The hash in the document refers to the preceding code commit; explain this distinction if asked. If the coordinator requires a different convention for the hash inside the report, follow their instructions.
7. Do not make or push post-deadline commits to the submitted branch.

Submission message (replace all placeholders):

Candidate Full Name: [your name]
College Roll Number: [roll number]
Selected Problem Statement: Problem 4 – AI Voice Agent Safety & Invariant Verification
GitHub Repository URL: https://github.com/YOUR_USERNAME/voiceguard-ai
Frozen Target Git Commit SHA: [final 40-character SHA]

The assignment PDF specifies 5 PM IST on Sunday; your stated deadline of 2 PM takes priority for your planning. GitHub upload and coordinator submission must be performed by you; neither has been done here.
