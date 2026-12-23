# FrankTubeSearch

Add browser-based search to a mirror of Frank Philipse’s Electron Tube Data Sheets. Visitors can find full data sheets, short data, Vade Mecum pages and equivalent tube types. [Try the Brazilian mirror](https://tubedata.altanatubes.com.br/search/).

The browser downloads a JSON catalog when the page opens. Typing a query and changing pages happen locally. Your web server only needs to serve static files. Python 3.9 or later is required to rebuild the catalog, with no third-party packages. You can run the generator on a separate machine. No ASP.NET or SQL Server installation is required.

## Try it locally

Start the preview server from the repository root.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory Web
```

Open [http://127.0.0.1:8000/search/](http://127.0.0.1:8000/search/). Use HTTP even for a local preview because the page fetches JSON files. The repository includes a working catalog and header images. The actual data sheets, other mirror pages and torrent files come from your mirror.

Here, ␠ represents one space.

| Enter | What to expect |
| --- | --- |
| `ECC83` | Partial, case-insensitive matches followed by equivalents |
| `␠ECC83␠` | An exact code, including a space on each side |
| `␠6A` | Codes beginning with 6A, using a leading space |
| `6_6` | One character between the two sixes |
| `12%7` | Any sequence of characters between 12 and 7 |

The search checks each tube’s own list of equivalents. For example, searching for ECC83 finds 12AX7 sheets because the 12AX7 list contains ECC83. Equivalence is directional. The search shows up to 200 results, ten per page.

## Install on an existing mirror

These instructions assume that your mirror serves the data sheets at `/sheets/`, short data at `/short/` and header images at `/attrib/`. The examples use `/srv/frank/Web` as the document root. Substitute your own path.

**Keep your existing server configuration.** [Web/web.config](Web/web.config) contains an HTTPS redirect and a script policy tied to the Brazilian domain. Copying it to another IIS site can send visitors to the wrong mirror. Use the individual files below.

### 1. Install the search page

Back up any existing `search` directory outside the document root. If you already have a search service, test the static files in a separate directory before switching over. The generator always writes to `search/database.json` under the root you give it.

For a new Linux installation, run these commands from the repository root.

```sh
WEB=/srv/frank/Web
TOOLS=/srv/frank/Atualizador

mkdir -p "$WEB/search" "$TOOLS"
cp Web/search/index.html Web/search/search.js Web/search/links.json "$WEB/search/"
cp Atualizador/gerar.py Atualizador/base-inicial.json.gz "$TOOLS/"
```

On Windows, copy the same files using this layout. Keep the generator and its seed file outside the public directory.

```text
Frank/
├── Atualizador/
│   ├── gerar.py
│   └── base-inicial.json.gz
└── Web/                       document root
    ├── attrib/                mirror images
    ├── sheets/                full data sheets
    ├── short/                 short data and Vade Mecum
    ├── vs_dbf/                source tables from Frank
    └── search/
        ├── index.html
        ├── search.js
        ├── links.json
        └── database.json      generated in step 2
```

If any header images are missing, copy them from [Web/attrib](Web/attrib). A mirror hosted under a path such as `/tubes/` needs the root-relative links in [index.html](Web/search/index.html) and the data sheet URL construction in [search.js](Web/search/search.js) adjusted to that prefix.

### 2. Build the catalog

Use the five files from **your mirror’s latest successful sync** in `Web/vs_dbf/`. The generator reads `sources.dbf`, `equivalent.dbf`, `sheets.dbf`, `vademecum.dbf` and `short.dbf`. They are Windows-1252 delimited text files. Keep their original names and encoding.

On Linux, use the variables from step 1.

```sh
python3 "$TOOLS/gerar.py" --web "$WEB" &&
    chmod 0644 "$WEB/search/database.json"
```

The generator replaces a changed index with a temporary file. On Linux the new file may be readable only by its owner. Set its permissions after each successful run so the web server can read it. If you use group-based access, apply your equivalent read permissions instead.

On Windows, use PowerShell with the path to your own mirror.

```powershell
py -3 "D:\Frank\Atualizador\gerar.py" --web "D:\Frank\Web"
```

`--web` points to the **document root**, not the search folder. Omit it when `Atualizador` and `Web` are siblings, as shown above. The update account needs read access to the tables and permission to create and replace files in `search/`. The web server needs only read access.

The generator updates **only** `database.json`. It keeps previous records and equivalents, including entries missing from newer tables. On first use it starts with the bundled historical seed. Back up your current index before rebuilding from scratch. The seed cannot recover entries added and subsequently removed since that snapshot. On a partial mirror, some historical results may point to unavailable files.

### 3. Configure the web server and page

- Serve `/search/` with `index.html` as its default document. If a previous search application still handles that URL, change its mapping to static files.
- Serve `.js` as JavaScript and `.json` as `application/json`. Allow the browser to load the script, images and JSON files from the same origin. The page also uses inline styles. IIS administrators can review [Web/search/web.config](Web/search/web.config) for the search-specific policy.
- In `index.html`, replace the Brazilian page title and review the navigation, credits and language hints. Keep the element IDs and `data-download` attributes used by the script. The supplied page includes `noindex,nofollow`. Remove that tag if you want search engines to index the page.
- Edit [links.json](Web/search/links.json) once for both languages. Set `torrent` to your actual torrent URL and `magnet` to the complete magnet URI, including `xt`. Use literal ampersands in JSON. If you do not offer torrents, remove the download rows in both languages and the `links.json` fetch at the end of `search.js`.
- Link to `/search/` from your mirror’s navigation. Test a full sheet, a short-data file and an equivalent from the results.

## Refresh after rsync

Keep your current rsync source, authentication and transfer options. If the transfer root is the mirror’s document root, add `--exclude='/search/'` to protect the local search files. Review any `--delete-excluded` option and check a dry run before enabling deletions.

Run the generator only after the transfer succeeds. This Linux example assumes your existing sync script returns a nonzero exit status on failure. Replace the example script path with your own.

```sh
set -e
/usr/local/bin/sync-frank-mirror
python3 /srv/frank/Atualizador/gerar.py --web /srv/frank/Web
chmod 0644 /srv/frank/Web/search/database.json
```

Avoid overlapping updates. An unchanged catalog keeps its modification time. Reload the page to fetch a new catalog. If you use a CDN, allow `database.json` to revalidate after each sync.

[Integracao/FrankSync.py](Integracao/FrankSync.py) is the Windows job used by the Brazilian mirror. It depends on local paths, a specific disk label, cwRsync settings and file hashes. Use it as a reference. Other mirrors can call `gerar.py` directly from their own scheduler.

## Verify and troubleshoot

Open `/search/` and check the browser’s Network panel. The page should load `search.js`, `database.json` and `links.json` from your own host. A 403 usually calls for a permissions check. For a 404, verify the document root, filename case and server mappings. If a result opens the wrong URL, check the leading slash and the path prefix of your mirror.

Run the repository tests on Linux from a clean checkout with the bundled catalog.

```sh
python3 Atualizador/testes/atualizacao.py
python3 Atualizador/testes/verificar.py /usr/lib/chromium/chromium
python3 Integracao/teste_rsync.py
```

The first test checks incremental updates and preservation of manual edits. The second needs Chromium and compares 52 searches against 3,491 historical result rows. Adjust the browser path as needed. A newer catalog can legitimately differ. The third needs Python 3.12 or later and local rsync. It tests the sync workflow in temporary directories without contacting the upstream mirror.

## Credits

The catalog and header images come from Frank Philipse’s collection. The interface and search rules were adapted from the Brazilian mirror’s ASP.NET search. The original materials retain their respective rights.
