#!/bin/bash

# MicroClaw GitHub Push Script
# This script helps you push the repository to GitHub

echo "=========================================="
echo "MicroClaw GitHub Push Helper"
echo "=========================================="
echo ""

# Check if git is initialized
if [ ! -d .git ]; then
    echo "❌ Error: Not a git repository"
    exit 1
fi

# Check if there are uncommitted changes
if [ -n "$(git status --porcelain)" ]; then
    echo "⚠️  Warning: You have uncommitted changes"
    git status --short
    echo ""
    read -p "Do you want to commit them first? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git add -A
        read -p "Enter commit message: " commit_msg
        git commit -m "$commit_msg"
    fi
fi

# Check if remote exists
if git remote | grep -q origin; then
    echo "✅ Remote 'origin' already exists:"
    git remote -v
    echo ""
    read -p "Do you want to push to this remote? (y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Aborted."
        exit 0
    fi
else
    echo "📝 No remote repository configured."
    echo ""
    echo "Please create a GitHub repository first:"
    echo "  1. Go to https://github.com/new"
    echo "  2. Repository name: microclaw"
    echo "  3. DO NOT initialize with README"
    echo "  4. Click 'Create repository'"
    echo ""
    read -p "Enter your GitHub username: " username
    
    if [ -z "$username" ]; then
        echo "❌ Username cannot be empty"
        exit 1
    fi
    
    echo ""
    echo "Choose authentication method:"
    echo "  1. HTTPS (recommended for beginners)"
    echo "  2. SSH (requires SSH key setup)"
    read -p "Enter choice (1 or 2): " -n 1 -r auth_choice
    echo ""
    
    if [ "$auth_choice" = "1" ]; then
        remote_url="https://github.com/$username/microclaw.git"
    elif [ "$auth_choice" = "2" ]; then
        remote_url="git@github.com:$username/microclaw.git"
    else
        echo "❌ Invalid choice"
        exit 1
    fi
    
    echo ""
    echo "Adding remote: $remote_url"
    git remote add origin "$remote_url"
fi

# Rename branch to main if needed
current_branch=$(git branch --show-current)
if [ "$current_branch" != "main" ]; then
    echo ""
    echo "📝 Renaming branch from '$current_branch' to 'main'"
    git branch -M main
fi

# Push to GitHub
echo ""
echo "🚀 Pushing to GitHub..."
if git push -u origin main; then
    echo ""
    echo "=========================================="
    echo "✅ Successfully pushed to GitHub!"
    echo "=========================================="
    echo ""
    echo "Your repository is now available at:"
    remote_url=$(git remote get-url origin)
    if [[ $remote_url == https://* ]]; then
        repo_url=${remote_url%.git}
        echo "  $repo_url"
    else
        # Convert SSH URL to HTTPS for display
        repo_url=$(echo $remote_url | sed 's/git@github.com:/https:\/\/github.com\//' | sed 's/\.git$//')
        echo "  $repo_url"
    fi
    echo ""
    echo "Next steps:"
    echo "  1. Visit your repository"
    echo "  2. Add topics: ai, agent, llm, python, multi-agent"
    echo "  3. Update repository description"
    echo "  4. Share with the community!"
else
    echo ""
    echo "=========================================="
    echo "❌ Push failed"
    echo "=========================================="
    echo ""
    echo "Common issues:"
    echo "  1. Repository doesn't exist on GitHub"
    echo "  2. Authentication failed (check credentials)"
    echo "  3. No permission to push"
    echo ""
    echo "For HTTPS authentication:"
    echo "  - Use Personal Access Token instead of password"
    echo "  - Generate at: https://github.com/settings/tokens"
    echo ""
    echo "For SSH authentication:"
    echo "  - Ensure SSH key is added to GitHub"
    echo "  - Test with: ssh -T git@github.com"
    exit 1
fi
