# Publish Fjäder on GitHub

The repository contains the program, installers and tests. GitHub Pages serves the static website from the docs folder. Publishing the website does not run the desktop application on GitHub.

## 1. Prepare the repository

Use the extracted **Fjader-GitHub** folder. Its top level should contain README.md, LICENSE, PKGBUILD, fjader-app, fjader/, tests/, docs/ and .github/workflows/checks.yml. The folder already includes a .gitignore and .gitattributes. Do not copy browser profiles, generated shortcuts, private configuration, old archives, personal screenshots or package build directories into it.

1. Sign in to GitHub and open [New repository](https://github.com/new).
2. Choose your account, use **fjader** as the repository name, and choose **Public** if you want to use GitHub Pages on a free personal plan. Suggested description — “Desktop web apps with Firefox or LibreWolf, isolated profiles and real uBlock Origin.”
3. Leave the README, license and gitignore options empty because they are already included. Create the repository and copy its HTTPS URL.

## 2. Upload from CachyOS

Open a terminal inside the extracted Fjader-GitHub directory. Use a fresh directory, outside any other Git checkout. If Git has never been configured, set the author name and a public or GitHub-provided no-reply address you want displayed on commits. Review the MIT license and attribution before publishing.

```sh
git init -b main
git add .
git update-index --chmod=+x Installera fjader-app install-bazzite.sh
git status --short
git diff --cached --stat
```

Check the file list. If the correct files are staged, replace YOUR-USERNAME below with your GitHub account name and run the following.

```sh
git commit -m "Add Fjäder web app manager and installation guides"
git remote add origin https://github.com/YOUR-USERNAME/fjader.git
git push -u origin main
```

Use the Git credential manager or [GitHub CLI authentication](https://cli.github.com/manual/gh_auth_login) if prompted. Never put a token in the URL or a project file. If you already created a nonempty repository, clone it and copy the project files into that checkout before committing. Do not force-push over its history.

Open the repository and check **Actions → Checks**. The workflow tests the portable build on Windows and Ubuntu, with a separate GTK job. If Actions are disabled, review **Settings → Actions → General**. Address failed checks before releasing.

## 3. Turn on GitHub Pages

1. Open **Settings → Pages** in the repository. Under **Build and deployment**, choose **Deploy from a branch**.
2. Select **main** and **/docs**, then **Save**.
3. Check **Actions** for the Pages deployment. When it finishes, open **Settings → Pages → Visit site**. For a project named fjader the URL normally looks like `https://YOUR-USERNAME.github.io/fjader/`.
4. Verify the source, ZIP and installation links. Update the release tag and archive name in docs/index.html and README.md for each release.
5. On the repository home page, edit **About** and add the published site URL. Useful topics include `firefox`, `librewolf`, `web-apps`, `gtk4` and `bazzite`.

The site uses only local resources and does not need a build service, API key or analytics account. To preview it locally open docs/index.html. The download buttons point to the versioned release archive. Changes pushed to docs on main trigger the next deployment.

## 4. Publish a release

After testing, open **Releases → Draft a new release**. Create a tag such as **v1.2.5** targeting the tested main commit. Add a title and notes that identify tested platforms and known issues. Keep Bazzite marked experimental until desktop testing is complete. Attach the installation ZIP and its checksum before publishing. GitHub includes source archives for the tag. Do not upload a separate copy of the entire development folder.

For an optional Arch artifact, build from a clean checkout of that exact commit on Arch or CachyOS. Review the package contents and build metadata for personal paths, package lists and packager identity before sharing it. Publish only a package you built and verified yourself.

```sh
makepkg -s
pacman -Qlp ./fjader-1.2.5-1-any.pkg.tar.zst
sha256sum fjader-1.2.5-1-any.pkg.tar.zst > SHA256SUMS
```

Attach the package and SHA256SUMS to the release, state whether it is signed, then publish. Avoid redistributing third-party Qt or browser binaries without checking their separate license terms. The source installers fetch their own dependencies.

### Standalone Arch recipe

The root PKGBUILD builds the working tree for local development. For distribution,
use a reviewed commit that has been pushed to GitHub. From a clean checkout run

```sh
commit=$(git rev-parse HEAD)
mkdir -p dist/aur
curl -fL "https://github.com/crowkie/fjader/archive/$commit.tar.gz" -o "dist/aur/fjader-$commit.tar.gz"
python packaging/cachyos/aur.py "dist/aur/fjader-$commit.tar.gz" > dist/aur/PKGBUILD
cd dist/aur
makepkg --verifysource
makepkg -s
makepkg --printsrcinfo > .SRCINFO
```

The generated recipe pins the commit and SHA-256 and builds from the extracted source.
Review both generated files before submission. Update the version in
`fjader/__init__.py` before building. Use `python -B packaging/release.py --links` to refresh the release pages and
`python -B packaging/release.py --zip dist` from the clean release commit to build the ZIP.
Publish the assets before merging the links to main.

## Release checklist

- [ ] The public repository contains only project files and its license. Review all new commits for private information.
- [ ] The GTK and portable jobs pass on GitHub. Create, edit, launch and remove an app on each target desktop.
- [ ] Test native Firefox and LibreWolf, then each browser Flatpak on Bazzite. Verify profile locking and retained login behavior after a clean restart.
- [ ] Test the Windows Start menu links, icons, app renaming and uninstaller under a regular account with spaces in its home path.
- [ ] Confirm uBlock Origin is active using the extension's own dashboard. Test shortcut suppression, compact and system title bars, file uploads, audio, video, notifications and external links.
- [ ] Check the site on a phone and desktop and verify the download links. Label unfinished platforms experimental.

## References

[GitHub's guide to uploading local code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github) · [Configuring Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Managing releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)
