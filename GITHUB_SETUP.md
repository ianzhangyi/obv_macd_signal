# Push this project to GitHub

Your local project is ready and the first commit is done. Follow these steps to create the repo on GitHub and push.

## 1. Create the repository on GitHub

1. Open **https://github.com/new**
2. **Repository name:** `us-stock-trend-following` (or any name you prefer)
3. **Description (optional):** `US stock price-volume trend following strategy`
4. Choose **Public** (or Private)
5. **Do not** check "Add a README", "Add .gitignore", or "Choose a license" (you already have these locally)
6. Click **Create repository**

## 2. Connect and push from your PC

In a terminal, from the project folder:

```powershell
cd C:\Users\Yi\us-stock-trend-following

# Add GitHub as remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/us-stock-trend-following.git

# Push (first time: set upstream for master)
git push -u origin master
```

If your default branch is `main` instead of `master`:

```powershell
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/us-stock-trend-following.git
git push -u origin main
```

## 3. Clone on another machine (optional)

After the repo exists on GitHub:

```powershell
git clone https://github.com/YOUR_USERNAME/us-stock-trend-following.git
cd us-stock-trend-following
```

Then follow the **Setup** section in [README.md](README.md) (venv + `pip install -r requirements.txt`).
