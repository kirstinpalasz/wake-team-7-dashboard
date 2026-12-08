# Beat the Line

**Live app:** https://wake-team-7-beat-the-line.streamlit.app/

A dashboard for Jaxon Smith, Director of Betting Products at Endzone Football,
to help decide whether to launch a paid weekly report on the NFL games the
betting market tends to misjudge. It covers 2023 through week 9 of 2026 and
answers four questions:

1. How accurate is the market?
2. Where does the market get it wrong?
3. Which teams beat the market?
4. What explains it on the field?

---

## Run it on your laptop

```bash
conda create -n dashboard python=3.12 -y
conda activate dashboard
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then fill in the password
streamlit run streamlit_app.py
```

## Test it

```bash
pytest
```

The connection tests run anywhere. The database tests skip until
`.streamlit/secrets.toml` exists, and `tests/test_connection.py` fails until
`database` names your team's database.

## Deploy it on Streamlit Community Cloud

You do this once, during the roadmap's hello-world deploy task; `/dashkit:build-next` walks you through it. After that, every merge to `main` redeploys the app.

1. At [share.streamlit.io](https://share.streamlit.io), **Create app** → **Deploy a public app from GitHub**.
2. Pick this repository, branch `main`, main file `streamlit_app.py`.
3. **Advanced settings:** Python 3.12, and paste the contents of your `secrets.toml` into **Secrets**.
4. Deploy, then paste the app's link at the top of this README.

## What is where

| Path | What it is |
|---|---|
| `streamlit_app.py` | The screens |
| `dashboard/db.py` | Every connection setting, and why |
| `dashboard/metrics.py` | One function per figure on screen |
| `dashboard/charts.py` | Headlines, number tiles, and charts in the house style |
| `.streamlit/config.toml` | The app's colors and font |
| `tools/progress.py` | The two-line progress tracker the skills show |
| `tests/` | The tests; `test_connection.py` proves the app reads your database |
| `briefs/stakeholder-email.md` | Your stakeholder brief: one person, one decision, exactly 4 high-level business questions. Start the spec with `/dashkit:spec briefs/stakeholder-email.md` |
| `spec.md` | What to build (written with `/dashkit:spec`) |
| `design.md` | Each screen as drawn, and the style rules (screens drawn with `/dashkit:design`) |
| `ROADMAP.md` | Phases and critical path (written with `/dashkit:roadmap`) |
| `ROLES.md` | Who owns what |
| `CLAUDE.md` | What Claude Code reads at the start of every session |
