# Job Finder

*Read in: [Português](README.md)*

A Windows program that searches several job sites and shows the results on a page opened on your own computer. No Python to install, no account, no paid hosting: double-click `JobFinder.exe`, say what you are looking for and press **Refresh**. Search terms and sites are Brazilian, so the interface is in Portuguese.

## How it works

- **Three work models, each with its own settings:** Remote, Hybrid and On-site. Each has its own list of job titles, words to avoid and, where it makes sense, cities and the maximum days in the office (hybrid). You can turn on only the ones you want.
- **Results in tabs**, with a 🆕 badge on new jobs and the buttons "I applied", "Discard" and "Never this company". The **Applications** tab keeps the full history.
- **Data stays on your computer**, in `%APPDATA%\JobFinder` (profile, last search and what you marked). Nothing goes to a server.
- **Sources:** LinkedIn (no login), Gupy, Glassdoor, InfoJobs, Vagas.com, Remotar, Sólides and GeekHunter (the latter leans to tech and may come back empty in other fields). If one does not answer or brings nothing, the screen says so and the others carry on. Free-typed cities are searched on Gupy, LinkedIn and GeekHunter.
- **Filters:** a job title must contain every word of the job title you typed (plurals accepted); closed jobs are dropped (Gupy and LinkedIn still list them); the same job reposted with another number in the title (`[Job-123]`, `REF#123`) counts once; jobs with no stated work model have their description read to tell remote, hybrid and on-site apart; and for hybrid you can turn on "drop jobs that do not say how many days in the office". A panel explains why some jobs were left out.
- **Suggestions:** while you type a job title, the program suggests similar terms.

## Limits

- Windows only; antivirus may warn because the `.exe` is unsigned.
- No e-mail and no schedule: the **Refresh** button searches on the spot.
- Chromium is bundled (some sources need it), so the folder is large.
- Websites change: if a source changes its layout or API, it stops returning jobs until the code is updated. The others keep working.

## How to use

Without building the `.exe` (needs Python):

```bash
pip install -r requirements.txt
playwright install chromium
python -m app.main
```

To build the `.exe`: `powershell ./build_exe.ps1`, inside `job-finder/`. The result is `dist/JobFinder/JobFinder.exe`; hand over the whole `JobFinder` folder.

`app/perfil_exemplo.json` shows a full profile as an example.

## Structure

| Folder/file | What it does |
|---|---|
| `app/main.py` | Starts the local server and the browser |
| `app/servidor.py` | Pages and API of the screen |
| `app/coleta.py` | Searches the sources, drops repeated and closed jobs |
| `app/filtro.py` | Applies the profile to each job |
| `app/perfil.py`, `app/estado.py` | Profile and what you marked |
| `app/local.py` | Reads the work model and office days |
| `app/web/` | The page |
| `fontes/` | One module per job site |
| `tests/` | Tests |

Tests: `python -m pytest tests`.
