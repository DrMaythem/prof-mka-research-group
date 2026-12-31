# Academic Excellence — module folders

This is the single editable source directory for the website's virtual labs.

- Each immediate subfolder is one academic module (for example, `CCP` or `AI`).
- Upload complete HTML or HTM lab files directly inside the module folder. Number filenames to set the display order; the website reads each HTML title and description where available.
- Keep any supporting CSS, JavaScript, image or other asset files in the same folder (or its own subfolder), with their relative paths intact.
- Put student documents, slides, PDFs, code files and other resources in a `materials` subfolder. The website lists recognized study-material files automatically.
- An optional `module.json` can specify the displayed module name and description, for example:

```json
{"title":"Artificial Intelligence (AI)","description":"Interactive AI learning activities and study materials."}
```

Existing CCP virtual labs are in `Labs/CCP/`. Upload replacements using their existing file names to preserve their public URLs.

Every commit to main runs the existing GitHub Pages workflow. It scans the module folders, generates the module cards, lists labs, provides navigation, copies supporting assets, and regenerates SEO metadata and the XML sitemap. New modules and labs appear after a successful deployment. Removed files disappear after the next successful deployment.

Do not edit generated pages under `site/labs/`; edit the original HTML files here instead. Only upload content intended for public access.
