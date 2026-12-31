# Academic Excellence — Lab source files

Place editable virtual labs and learning materials inside **`site/Labs/<ModuleCode>/`**. For example, the existing Concurrent Programming module uses `site/Labs/CCP/`.

- To add a lab, upload its HTML file in the appropriate module folder, and commit to main.
- To add a module, create a new folder inside `site/Labs/`, add its HTML labs and optional supporting materials. An optional `module.json` supplies the module title, description and related details.
- Keep existing lab filenames to preserve their public links.
- GitHub Actions automatically rebuilds Academic Excellence, module pages, lab links and the sitemap.
- The build generates public lab pages in a separate staging directory, at lowercase `labs/` URLs. Do not edit generated pages.
