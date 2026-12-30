# Prof. MKA Research Group — Excel-driven website (version 4)

Eight separate pages introducing the group, its research leader, research, publications, achievements, members and ranks, collaborations, and contact details. The **single** source workbook is **data/Research_Group.xlsx**.

## Preview on your computer (recommended)

1. Extract this ZIP into a folder.
2. Double-click **Start Local Preview.bat** (Windows, Python 3 installed) or run `python scripts/preview.py` from the extracted folder. On macOS/Linux, run `python3 scripts/preview.py`.
3. Your browser will open the home page. The local server reads the latest Excel file automatically on each page load.
4. After editing and saving the workbook, refresh the page. Leave the preview terminal running.

You may also double-click `site/index.html` for a quick offline preview of the included data snapshot. Browsers do not let a file:// web page silently read another file on your computer, so that preview has a **Load current Excel workbook** control. Select your saved workbook to update the current page. Use the local server for automatic updates across all pages.

## Publish or update GitHub Pages

1. Use your existing public repository, or create a public repository named `prof-mka-research-group`.
2. Upload the extracted contents of this ZIP, including the hidden `.github` folder. Keep the directory structure intact. Do not upload the ZIP itself or nest the files in another folder.
3. If upgrading an earlier version, remove the old `data/Member_Rankings.xlsx` and use the merged `data/Research_Group.xlsx`. Preserve any newer records you entered after this package was produced by transferring them to this workbook.
4. Open **Settings → Pages**, select **GitHub Actions** as the source. Open **Actions** and check the **Build and publish research group** workflow. If needed, run it manually.
5. After successful deployment, the site will normally be available at `https://USERNAME.github.io/prof-mka-research-group/`.

For later updates, edit the workbook in Excel, save it, upload and replace **data/Research_Group.xlsx** in GitHub, and commit to `main`. The workflow deploys the current workbook and a fallback data snapshot; the hosted pages read the live deployed workbook on every page load. Wait for the successful Pages deployment, then refresh the public page. Saving a local file alone cannot change a public GitHub site.

## Single workbook: data/Research_Group.xlsx

Keep the worksheet names and column headers unchanged.

| Worksheet | Content |
|---|---|
| Profile | Research leader biography and public academic links |
| Research Areas | Themes and descriptions |
| Publications | Published papers and citations — green Published label |
| Projects | Published/Completed (green) or Ongoing (light blue); Completed does not necessarily mean published |
| Achievements | Awards, recognitions and optional approved images |
| Members | Member name, role, expertise, image, link, Publish and Ranking |
| Ranking Categories | Twelve categories, types and badge filenames |
| Collaborations | Verified external co-author affiliations |
| Grants / Supervision / News | Optional public records |

Set **Publish = Yes** for public research, publication, achievement, grant, supervision and news records. On the Members and Collaborations sheets, complete rows are displayed when Publish is Yes or blank; set it to No to exclude a row.

### Members and rankings

In **Members**, fill the name and select a rank from the dropdown in column G (Ranking). Members with no ranking yet appear in **Awaiting ranking**. For a person with multiple categories, add another row with the same name and the additional ranking. Duplicate name/rank pairs are ignored. Badge definitions live in **Ranking Categories**; badge images are in `site/assets/rankings/`. Members with an unrecognized rank are shown with a warning below their profile, so typographical mistakes are visible. The latest workbook contains Dr. Maythem K. Abbas Al-Adilee as Research Laureate and Mariia Ivanova as Accomplished Researcher. Both appear in their rank categories; the group leader is no longer skipped when a valid rank is assigned. Member cards use the Image, Role, Expertise and Link columns.

### Member photographs

Place public portraits under `site/assets/Members/`. In the Members worksheet's Image column, put the relative website path, such as `assets/Members/Ivanova Mariia.jpeg`. Match the filename, extension, capitalization and folder exactly. Spaces are supported. The existing research leader portrait is at `assets/portrait.webp`.

When upgrading, **merge these files into the existing website; do not delete your existing member photos**. The supplied workbook links Mariia Ivanova to `assets/Members/Ivanova Mariia.jpeg`; this package retains that exact reference. If a member image file is absent, initials appear instead of a broken image.

### Troubleshooting outdated rankings

If the page is opened by double-clicking an HTML file and shows an offline snapshot warning, click **Load current Excel workbook** and select your latest Excel file, or run the local preview launcher and then refresh after every Excel save. If the public GitHub site shows a snapshot warning, verify that the current workbook is at `data/Research_Group.xlsx`, the latest deployment in **Actions** succeeded, and Pages is set to deploy via GitHub Actions. The Members page now explicitly says whether the current workbook or an old snapshot is being used.

### Collaborations

Use one row for each confirmed co-author–external institution affiliation. Any institution other than APU is considered external, including other Malaysian institutions. APU-only affiliation rows are excluded. If a person has multiple affiliations, list the confirmed external affiliations in separate rows.

| Column | What to enter |
|---|---|
| Institution | External university or organisation |
| Collaborator | Co-author's name |
| Country | Country of affiliation, e.g. China, or city and country, e.g. Changchun, China |
| Description | Optional paper or affiliation context |
| Link | Optional DOI or verified source |
| Publish | Yes or blank to display; No to hide |

A city-and-country value such as `Changchun, China` is now correctly counted and tagged as **China** on the map. The original location remains visible on the collaborator card. A row with no country still appears in the list but receives no map marker; country names that cannot be matched to the map remain visible in the tags.

This release retains Musharaf Hassan — College of Information and Technology, Jilin Agricultural University, Changchun, China — from the supplied workbook. The map displays one collaborator, one external institution and one country. Do not infer affiliations or countries from names or conference venues.

## File structure

```
data/Research_Group.xlsx
site/index.html
site/leader.html
site/research.html
site/publications.html
site/achievements.html
site/members.html
site/collaborations.html
site/contact.html
site/style.css
site/main.js
site/workbook.js
site/collaboration-map.js
site/data/records.js
site/data/countries-110m.js
site/assets/rankings/
scripts/build_data.py
scripts/preview.py
.github/workflows/deploy.yml
requirements.txt
Start Local Preview.bat
Start Local Preview.sh
```

Map geometry: Natural Earth public-domain data, distributed by [world-atlas 2.0.2](https://github.com/topojson/world-atlas). It is bundled with the website; no map API key is required.

## Privacy

Public GitHub repository files and the deployed workbook are publicly readable even if individual records are marked Publish=No. Keep confidential fields and files **out of the public repository**. Confirm permission for names/photos and verify academic attribution. The full private CV is intentionally excluded.
