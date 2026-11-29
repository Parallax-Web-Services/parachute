# Parachute

Parachute helps you plan a move between digital platforms. Select one or more sources and destinations to build a checklist and download it as JSON. The planner runs entirely on your device and never connects to provider accounts.

## Run the planner

Download or clone this repository and open `index.html` in your browser. The HTML, CSS, and JavaScript work offline. You can also serve the directory with any static web server.

## What the download contains

For example, selecting ChatGPT and Claude as sources and **Portable archive** as the destination creates two routes. The plan includes the selected platforms, each source and destination pair, the creation time, and a checklist for reviewing export coverage. Each route starts with `requires_compatibility_review`. The planner leaves exporting, importing, and checking the actual data to you.

## Hosting migrations

Open [the hosting planner](hosting.html) or select **cPanel / WHM** or **Laravel Forge** in the main planner. The standalone HTML includes its scripts and styles and works offline. Try the two-site sample or choose a local JSON export for one server.

* WHM [listaccts](https://api.docs.cpanel.net/openapi/whm/operation/listaccts/) uses `data.acct`. Primary account domains are the starting inventory. Addon domains, mail, DNS zones and redirects require separate review.
* [Laravel Forge](https://forge.laravel.com/api-documentation#list-sites) uses `sites` or site resources in JSON:API `data`. Each record needs a hostname in `name` or `attributes.name`. Check pagination and obtain every page separately.

The manifest includes valid primary hostnames, optional Forge hostname aliases and recognized PHP versions, and per-site preparation, application, HTTPS renewal and rollback checks. Checkmarks record the operator’s observations. Exports omit raw provider records, deployment URLs, credentials and file contents. The planner processes one file at a time and does not connect to systems or perform transfers.

## License

[MIT](LICENSE)
