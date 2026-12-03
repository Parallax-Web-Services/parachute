# Parachute

Parachute helps you plan a move between digital platforms. Select one or more sources and destinations to build a checklist and download it as JSON. The planner runs entirely on your device and never connects to provider accounts.

## Run the planner

Download or clone this repository and open `index.html` in your browser. The HTML, CSS, and JavaScript work offline. You can also serve the directory with any static web server.

## What the download contains

For example, selecting ChatGPT and Claude as sources and **Portable archive** as the destination creates two routes. The plan includes the selected platforms, each source and destination pair, the creation time, and a checklist for reviewing export coverage. Each route starts with `requires_compatibility_review`. The planner leaves exporting, importing, and checking the actual data to you.

## Hosting migrations

### Capture a WHM server in one step

Download [parachute-capture.py](parachute-capture.py) and run it with Python 3.6 or later on the source host, using an account authorized to list the cPanel accounts in scope.

```sh
python3 parachute-capture.py --output my-migration.html
```

The helper calls the installed WHM CLI with `--output=json listaccts want=domain`, requests primary domains only, and writes a new HTML planner with a private inventory and owner-only permissions. Open the file in a browser on your own computer. It already contains the sites and verification steps. The helper never connects over SSH, installs software, changes a live account, or uploads the inventory. A restricted WHM identity returns only the accounts it can see. Use `--help` for the output location and alternate WHM executable path. Existing output files are preserved.

For an existing Forge inventory, use `python3 parachute-capture.py --forge-json sites.json --output forge-migration.html`. The generated file is private: it contains hostnames, any recognized aliases, and any reported PHP versions. The raw source export and credentials are excluded.

### Work with an existing export or sample

Open [the hosting planner](hosting.html) or select **cPanel / WHM** or **Laravel Forge** in the main planner. The standalone HTML includes its scripts and styles and works offline. Try the two-site sample or choose a local JSON export for one server.

Choose where the sites will run. The download records the destination, the server provider if you selected one for Forge, and a deployment check for each site. Changing the target starts a fresh set of checks against that target. A link such as `hosting.html?to=Laravel%20Forge#cpanel` opens the matching route. For a guest on hardware you operate, choose **My own server or VM**.

* WHM [listaccts](https://api.docs.cpanel.net/openapi/whm/operation/listaccts/) uses `data.acct`. Primary account domains are the starting inventory. Addon domains, mail, DNS zones and redirects require separate review.
* [Laravel Forge](https://forge.laravel.com/api-documentation#list-sites) uses `sites` or site resources in JSON:API `data`. Each record needs a hostname in `name` or `attributes.name`. Check pagination and obtain every page separately.

The manifest includes valid primary hostnames, optional Forge hostname aliases and recognized PHP versions, and per-site preparation, application, HTTPS renewal and rollback checks. Checkmarks record the operator’s observations. Exports omit raw provider records, deployment URLs, credentials and file contents. The planner processes one file at a time and does not connect to systems or perform transfers.

### Check the helper and rebuild the embedded page

Run `python3 -m unittest discover -s tests` from the repository. Tests launch a local fake WHM CLI. After editing `hosting.html`, run `python3 scripts/embed_planner.py` and commit the updated helper for the single-file download.

## License

[MIT](LICENSE)
