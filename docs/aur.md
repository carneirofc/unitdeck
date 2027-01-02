# Publishing on the AUR

For the maintainer. `packaging/arch/` is the package's source: `PKGBUILD`, `.SRCINFO` and a
`LICENSE` (0BSD) that covers those files only. UnitDeck itself stays MIT. The `.desktop` and
metainfo files beside them belong to the app and are not sent to the AUR; the build takes them
from the clone.

The package is `unitdeck-git`: it builds the newest commit of the GitHub repository. Read the
[AUR submission guidelines](https://wiki.archlinux.org/title/AUR_submission_guidelines) and the
[VCS package guidelines](https://wiki.archlinux.org/title/VCS_package_guidelines) before the
first submission: they are the authority, this page is the short way through.

## Before the first submission

1. The GitHub repository is public under the `url` in the `PKGBUILD`, and the commits to
   package are on its default branch: `makepkg` clones that, not this checkout.
2. `unitdeck` and `unitdeck-git` are still free: search the AUR and the official repositories.
3. The first line of the `PKGBUILD` names the maintainer in the usual form,
   `# Maintainer: Name <address at domain>`. Everything pushed to the AUR is public for good,
   the name and address in the git commits too: decide which address that is.
4. An AUR account with an SSH public key made for it, and in `~/.ssh/config`:

       Host aur.archlinux.org
         IdentityFile ~/.ssh/aur
         User aur

## Test the package

    scripts/package.sh -s                 # builds this checkout's HEAD, runs the tests in check()
    PKG_SOURCE= scripts/package.sh -sf    # the same from GitHub, as the AUR's users will
    namcap packaging/arch/PKGBUILD        # then namcap on the package file it printed

Better still, build in a clean chroot with `extra-x86_64-build` (package `devtools`): it finds
dependencies that are missing from the `PKGBUILD` but installed here. Install the result and
start the app once.

## First submission

    git -c init.defaultBranch=master clone ssh://aur@aur.archlinux.org/unitdeck-git.git
    cp packaging/arch/{PKGBUILD,.SRCINFO,LICENSE} unitdeck-git/
    cd unitdeck-git
    git config user.name  "..."           # the public identity chosen above
    git config user.email "..."
    git add PKGBUILD .SRCINFO LICENSE
    git commit -m "Initial import"
    git push origin master

Clone outside this checkout. An "empty repository" warning is expected; the push creates the
package. The AUR only takes the `master` branch, wants an up-to-date `.SRCINFO` in every commit,
and refuses large files, so never add a built package or the clones `makepkg` leaves behind.

## Later updates

New commits on GitHub need **no** update here: `pkgver()` works out the version when the user
builds. Push to the AUR only when the recipe changes (a dependency, a build step, a file that
moved), or now and then so that the version shown is not far behind:

1. Edit `packaging/arch/PKGBUILD` in this repository. Raise `pkgrel` when only the recipe
   changed; set it back to 1 when `pkgver` moved.
2. Set `pkgver` to what the build in "Test the package" named its package, and run
   `scripts/package.sh --srcinfo`. Commit both files here.
3. Copy the three files over the AUR clone, look at `git diff`, commit with a message that says
   what changed, push.

A new Python version needs a rebuild on the user's side, as for every Python package on the AUR.
Answer comments and out-of-date flags; if you stop maintaining it, disown the package so that
someone else can take over.

A release under a plain version number would be a second package, `unitdeck`, with the tag's
archive and its checksum as the source. `unitdeck-git` already provides and conflicts with it.
