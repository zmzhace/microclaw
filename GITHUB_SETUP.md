# GitHub Setup Instructions

## Step 1: Create GitHub Repository

1. Go to https://github.com/new
2. Repository name: `microclaw`
3. Description: `A lightweight, extensible AI agent framework with multi-agent support`
4. Choose: Public or Private
5. **DO NOT** initialize with README, .gitignore, or license (we already have these)
6. Click "Create repository"

## Step 2: Push to GitHub

After creating the repository, run these commands:

```bash
cd microclaw

# Add remote repository (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/microclaw.git

# Or if you prefer SSH:
# git remote add origin git@github.com:YOUR_USERNAME/microclaw.git

# Push to GitHub
git branch -M main
git push -u origin main
```

## Step 3: Verify

Visit your repository at: `https://github.com/YOUR_USERNAME/microclaw`

You should see:
- README.md with project description
- All source code files
- Documentation files
- Test files

## Optional: Add Topics

On your GitHub repository page, click "Add topics" and add:
- `ai`
- `agent`
- `llm`
- `chatbot`
- `python`
- `asyncio`
- `multi-agent`
- `tool-calling`

## Optional: Enable GitHub Actions

Create `.github/workflows/test.yml` for automated testing:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run tests
        run: |
          python test_basic.py
          python test_multi_agent.py
```

## Repository Settings Recommendations

### Branch Protection
- Protect `main` branch
- Require pull request reviews
- Require status checks to pass

### Security
- Enable Dependabot alerts
- Enable secret scanning

### Features
- Enable Issues
- Enable Discussions (optional)
- Enable Wiki (optional)

## Clone Instructions for Others

After pushing, others can clone your repository:

```bash
git clone https://github.com/YOUR_USERNAME/microclaw.git
cd microclaw
pip install -r requirements.txt
cp config.example.yaml config.yaml
# Edit config.yaml with your settings
python main.py
```

## Troubleshooting

### Authentication Issues

If you get authentication errors:

1. **HTTPS**: Use a Personal Access Token instead of password
   - Go to GitHub Settings → Developer settings → Personal access tokens
   - Generate new token with `repo` scope
   - Use token as password when pushing

2. **SSH**: Set up SSH keys
   ```bash
   ssh-keygen -t ed25519 -C "your_email@example.com"
   cat ~/.ssh/id_ed25519.pub
   # Add this to GitHub Settings → SSH and GPG keys
   ```

### Large Files

If you have large files (>100MB), consider using Git LFS:

```bash
git lfs install
git lfs track "*.db"
git add .gitattributes
git commit -m "Add Git LFS tracking"
```

## Next Steps

1. ✅ Create GitHub repository
2. ✅ Push code
3. ⏳ Add repository description and topics
4. ⏳ Enable GitHub Actions (optional)
5. ⏳ Set up branch protection (optional)
6. ⏳ Share with community!

---

**Note**: Remember to update the repository URL in this document and README.md after creating your repository.
