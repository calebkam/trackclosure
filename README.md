# SEQ track closure calendar (unofficial)

Shows South East Queensland train track closures by line and date.
Not affiliated with Translink or Queensland Rail.

A GitHub Actions job reads Translink's service alerts feed every 12 hours (about 5 am and 5 pm Brisbane time),
saves closures to `data/closures.json`, and publishes the page with GitHub Pages.

## Install as an app

- Android, or Chrome and Edge on a computer: open the site and choose **Install app**.
- iPhone or iPad: open the site in Safari, tap **Share**, then **Add to Home Screen**.

Offline, the app shows the closures it last saved.

## Set up

1. Create a new **public** repository and upload these files, keeping the folders.
2. The `.github` folder is hidden on many computers. If it does not upload, choose
   **Add file > Create new file**, name it `.github/workflows/update.yml`, and paste
   the contents in.
3. **Settings > Pages > Source:** choose **GitHub Actions**.
4. **Actions > Update closures > Run workflow**.
5. The run shows the address of your site.

## Check the first run

Line matching is automatic. Compare the page
with Translink's site. If closures are missing or on the wrong line, adjust the
filter and `LINES` in `scripts/fetch.py`.

## Notes

- GitHub can delay scheduled runs, and may pause them after 60 days without repository activity.
- The feed does not name closed sections, so `data/sections.json` holds them by Translink page address. Add new ones there, and station diagrams in `data/diagrams.json`.
- `data/manual.json` holds announced dates entered by hand. Edit or empty it as needed.
- Tests: `python -m unittest discover tests`
- Data: Translink open data, CC BY 4.0.
