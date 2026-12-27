## GitHub Stats Generator
This repo is a self-contained automation that generates a dynamic stat card for a GitHub profile.

![Top Languages](https://github.com/jshujshu/github-stats-generator/raw/main/top-langs.svg)

### How It Works
1. **Trigger:** A GitHub Actions workflow (`.github/workflows/generate-stats.yml`) automatically runs every 24 hours. It can also be triggered manually.

2. **Execution:** The workflow runs a Python script (`top_langs_generator.py`) with [uv](https://docs.astral.sh/uv/). The script uses only Python's standard library, and the actions and uv itself are pinned, so no unpinned package runs next to the token.

3. **Data Fetching:** The script uses a read-only, fine-grained personal access token (repo secret `GH_TOKEN`, with Metadata: read on all repositories) to call the GitHub API. It fetches a list of all repositories the user has access to, including private and organization-owned ones. This allows a more complete view of a user's languages than other similar tools.  

4. **Processing:** The script processes the user's repo data to calculate their top 5 most-used languages, excluding forks. HTML, CSS, Markdown and plain text don't count, and the percentages are shares of what's left. To change that, edit `EXCLUDED` in `top_langs_generator.py`.

5. **Image Generation:** The script then generates an SVG image that displays the user's top 5 most used languages. The theme matches Github's dark theme. 

6. **Output:** The generated SVG (`top-langs.svg`) is committed to the repo with the workflow's own `GITHUB_TOKEN`, only when it changed. A final step re-enables the schedule so GitHub doesn't switch it off after 60 days without commits.

This process ensures the stats card on your profile is always up-to-date without any manual intervention. 
