# Report submission: which zip to submit

> **Summary:** **Submit `main/zk67_adl94_qh229.zip`.** It is the real report website, with JavaScript. The `backup/` and `backup_plain/` folders are emergency copies only, used only if the course staff say the main one does not display.
> **Status:** Built by `tools/build_submission.py` from `report/web/index.html`. **Parent:** [report README](../README.md).
> **Next:** Test `main/zk67_adl94_qh229.zip` on a partner's computer, then upload it to the Cornell Box link Hunter provides.

| Folder | Zip | Use it for |
|---|---|---|
| `main/` | **`zk67_adl94_qh229.zip`** | **THE SUBMISSION.** The full website with scroll animations (JavaScript). |
| `backup/` | `zk67_adl94_qh229_backup.zip` | Backup only. Same look, no JavaScript: each scroll animation is shown as still pictures. |
| `backup_plain/` | `zk67_adl94_qh229_backup_plain.zip` | Last-resort backup only. Plain HTML page and pictures. |

- Every zip holds one flat folder named `zk67_adl94_qh229` with `index.html` on top, as the course rules ask. Unzip it and open `index.html` to check it.
- The YouTube video may not play when the page is opened straight from disk. The "Watch it on YouTube" link under it always works, and the video plays once the page is on a website.
- Do not edit anything here by hand. Change `report/web/index.html`, then run `python3 -I tools/build_submission.py` from `PICOL-ball/`. The build replaces the three folders and zips. This README stays.
- Portfolio copies: `picolball.html` is the main version, and `picolball_submission.html` is the backup.
