# Publish to GitHub

The packaged Git history starts on `main`. Use the local Git directory for publishing. If you have only the portable ZIP, initialize a repository in the extracted folder and create an initial commit first.

Once the team authorizes a private upload, open PowerShell in the repository directory. Install GitHub CLI if needed, authenticate, and configure Git to use the CLI credentials. Run creation for a new repository name. For an organization-owned project, prefix the creation name with the organization login.

```powershell
winget install --id GitHub.cli -e
# Open a new PowerShell window if the installation updated PATH.
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
gh repo create wifi-csi-human-activity-recognition --private --source . --remote origin --push --description 'Contactless human activity recognition using ESP32-C6, Wi-Fi CSI, hierarchical Logistic Regression and a real-time SSE dashboard.'
if ($LASTEXITCODE -ne 0) { throw 'Repository creation or push failed. Check the intended GitHub owner and repository name.' }
gh repo edit --add-topic 'esp32,esp32-c6,esp-now,wifi-csi,human-activity-recognition,machine-learning,signal-processing,iot,edge-computing,scikit-learn,server-sent-events,python'
gh repo view --json url,visibility
```

If a repository with that name already exists, verify its owner and intended content before taking any remote action. Before switching to public, confirm contributor consent, data and demo sharing permissions, applicable third-party notices, and the repository-wide licensing decision. [Licensing and provenance](licensing.md) · [GitHub CLI repository creation](https://cli.github.com/manual/gh_repo_create)
