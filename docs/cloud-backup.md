# Optional Google Drive / OneDrive project backups

LaTeXuno remains free and local-first. No subscription, sign-in to LaTeXuno, OAuth token, provider API, or internet is required for editing or making a backup copy. If you already use a desktop sync service, you can have that service sync your backup files. The provider's storage quota, availability, permissions and terms still apply.

## Configure a folder

1. Keep your usual LaTeXuno workspace on your computer, outside the backup folder.
2. Set up a sync folder using your provider's desktop client:
   - [Google Drive for desktop: mirror files](https://support.google.com/drive/answer/13401938). Prefer an existing locally available mirrored folder.
   - [Microsoft OneDrive: sync your computer's files](https://support.microsoft.com/en-us/onedrive/sync-your-computer-s-files-and-folders-with-onedrive). Choose an existing local OneDrive folder.
   - Any other locally writable folder (including a non-cloud backup disk) can be used. A provider client is not bundled; consult its platform support.
3. Create a dedicated folder such as `LaTeXuno Backups` inside that local destination. Confirm that the folder is private unless you intentionally want to share its contents. Do not select the project workspace or its parent.
4. Launch LaTeXuno with the actual absolute folder path. Replace these examples with your own path:

   Windows PowerShell:

   ```powershell
   py app.py --backup-dir "C:\Users\YourName\OneDrive\LaTeXuno Backups"
   ```

   macOS or Linux, using a folder appropriate to your setup:

   ```sh
   python3 app.py --backup-dir "/absolute/path/LaTeXuno Backups"
   ```

The optional native launcher (`desktop.py`) and portable browser-mode executable accept the same flag. With no flag, nothing is written to a backup folder. Editing and compiling continue as usual even if a backup destination is unavailable.

## Back up and recover

- Choose a project, select **Backup copy**, review the destination and confirm. LaTeXuno saves the current edit first and then produces a new timestamped folder containing a source ZIP. It will not replace an older backup.
- Wait for the local success message. If your provider is configured to sync this folder, verify the upload separately in its desktop client or web interface before relying on it. LaTeXuno does not check cloud delivery.
- To recover on another computer, wait until the desired `source.zip` is available locally, open LaTeXuno, select **Import ZIP**, and choose a new, unused project name. Compile and verify the imported project. Existing projects are not overwritten.
- The source ZIP uses the existing supported-source and image file list. It excludes generated PDF previews, local comments/review metadata, build settings, local Git history and unsupported files. Save the final PDF separately via **Open PDF**, and keep a separate full workspace backup if you need everything.
- To make the ZIP restorable through the current import UI, backups are limited to 2,000 files, 100 MB expanded and 21 MB compressed. A failed backup does not silently omit files to fit; use your own full-directory backup for bigger projects.
- Backups are not encrypted by LaTeXuno. Check the provider's permissions before storing private assignments, student IDs or unpublished research. Do not grant broad folder access just to use this feature.

## What this is not

This is user-initiated, one-way, versioned **source backup**, not live two-way project sync. There is no automatic deletion/retention, provider API, cloud health check, conflict merging, or live multi-user editing. Keep your live workspace separate, especially when two computers might edit the same project. Choose a trusted backup folder; cloud clients may sync temporary files, so only use the completed `source.zip`.

Future provider API integrations should be optional and separately reviewed: user consent and least-privilege OAuth, secure credential storage, offline queueing, version/conflict detection, retry/backoff, checksums, quota handling, explicit deletion policy, and tested recovery. Real-time collaboration is a separate architecture task ([#33](https://github.com/ohi07/LaTeXuno/issues/33)).

## Help test

Try two backups of a fictional assignment, change a paragraph between the copies, and recover the older ZIP into a fresh project. Then test an offline or unavailable destination and reconnect. Report your OS, client/version, local results and whether uploads finished, without sharing private file paths or actual coursework.
