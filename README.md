[![Web App](https://github.com/software-students-fall2026/final-project-milkfrog/actions/workflows/web-app.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-milkfrog/actions/workflows/web-app.yml)
[![speech](https://github.com/software-students-fall2026/final-project-milkfrog/actions/workflows/speech.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-milkfrog/actions/workflows/speech.yml)
[![minutes](https://github.com/software-students-fall2026/final-project-milkfrog/actions/workflows/minutes.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-milkfrog/actions/workflows/minutes.yml)

# StandupScribe

StandupScribe turns the recording of your standup into a standup report. You record the
meeting in the browser or upload a file, and our app finds out who said what. Then it writes
down what everyone did, what they are doing and what is blocking them.
Someone on the team checks the report, then it is posted to Discord.

It is running at https://standupscribe.duckdns.org

## Team

- [Kevin Han](https://github.com/kevinhan923)
- [Tony Dong](https://github.com/tongdong016)
- [Spark Fan](https://github.com/SparkFan-ui)
- [Yutong Xiao](https://github.com/yx3295-star)

## Subsystems

- [`web-app`](./web-app): website made with Flask. Image: [kevinhan923/standupscribe-web](https://hub.docker.com/r/kevinhan923/standupscribe-web)
- [`speech`](./speech): makes the transcript and finds out who is speaking. Image: [kevinhan923/standupscribe-speech](https://hub.docker.com/r/kevinhan923/standupscribe-speech)
- [`minutes`](./minutes): writes report and posts it to Discord. Image: [kevinhan923/standupscribe-minutes](https://hub.docker.com/r/kevinhan923/standupscribe-minutes)

The data and audio are in MongoDB.

## Installation

Everything runs in Docker, so the steps are the same on macOS, Windows and Linux.

You need:

- [Git](https://git-scm.com/downloads)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) on macOS and Windows, or
  [Docker Engine](https://docs.docker.com/engine/install/) on Linux.
- ports 8000 and 27017 have to be free

1. Open Docker Desktop.

2. In terminal or PowerShell. Clone the repo and go into it:

   ```sh
   git clone https://github.com/software-students-fall2026/final-project-milkfrog.git
   cd final-project-milkfrog
   ```

3. Make a `.env` file from the example, all the settings are in there. On macOS or Linux run
   `cp env.example .env`, on Windows run `Copy-Item env.example .env`.

4. Start everything:

   ```sh
   docker compose up --build -d
   ```

5. Check that `mongo`, `web`, `speech` and `minutes` are all `Up`:

   ```sh
   docker compose ps
   ```

### Demo mode

The example `.env` needs no keys. Every upload gets the same made up transcript of four people
and nothing is sent to Discord:

1. Go to [http://localhost:8000](http://localhost:8000), click **Register with an invite code**
   and use the code `demo-invite`.
2. Click **New meeting**, make a title, tick the box at the bottom and create it.
3. Upload [`fixtures/sample.m4a`](./fixtures/sample.m4a) from this repo.
4. When status is `naming`, click **Confirm speakers**. After a few seconds the report is there.

### Real mode

1. Make a free key at [console.groq.com/keys](https://console.groq.com/keys).
2. In Discord open the settings of a channel you own, go to **Integrations**, **Webhooks**, make a new
   webhook and copy its URL.
3. Open `.env`, change these lines and save:

   ```
   INVITE=your own invite code
   STT=groq
   LLM=groq
   GROQ_KEY=your Groq key
   DISCORD=your webhook URL
   ```

4. Run `docker compose up -d` again, it only reads `.env` when it starts.

The sample file only has beeps in it, so now upload or record a real meeting. Everyone on the team
registers with your invite code, then you can tick them when you make a meeting.
Put the number of people without an account in **Guests**. If you save a
voice sample on the **Voice enrollment** page, the app fills in your name by itself.

### Groq limits

Groq is free up to a limit

| | per hour | per day |
| --- | --- | --- |
| transcript | 30 minutes of audio | 2 hours of audio, at most 100 requests |
| report | no limit | 100 requests, one for each member who speaks |

The report also has a limit of 8,000 tokens per minute.
For a standup of 10 minutes with 4 people this is enough for about 12 standups a day.

If you go over it, the meeting ends with `stt failed` or the report has an error from Groq in it.

### On a server

With the steps above only you can open the website. If the whole team wants to use it, you need a
server with Docker and a domain that points to it.

1. Clone the repo on the server and make the `.env` like above.
2. In `.env` also set `SITE` to your address, for example `https://standup.example.com`, and
   `SECRET_KEY` to a long random text. `openssl rand -hex 32` makes one.
3. Run `docker compose --profile server up -d`. This also starts Caddy, it takes care of HTTPS.

### Stop

- `docker compose down` stops everything, or `docker compose down -v` deletes
  the data too. On a server use `docker compose --profile server down`.

### If it does not work

- `port is already allocated`, `address already in use` or `Ports are not available`: another
  program uses port 8000 or 27017.
- `.env not found`: do step 3 again.
- `Invalid invite code.`: use `demo-invite` in demo mode, or the one after `INVITE=` in your `.env` in real mode.
- `stt failed`: the key in `GROQ_KEY` is wrong.

## Starter data

The database can start empty. To get a meeting of four people with a report, register first and
then run:

```sh
docker compose run --rm -v "./fixtures:/fixtures" web python /fixtures/load.py
```

## Environment variables

They are all in [`env.example`](./env.example) except `MONGO_URI` (in `compose.yaml`).

- `MONGO_DB`: name of database
- `SECRET_KEY`: Flask session key
- `INVITE`: code to register
- `SITE`: address of the website, for the link in Discord
- `STT`: `fake` for demo transcript, `groq` for real
- `STT_MODEL`: model for transcript
- `LLM`: `fake` for demo report, `groq` for real
- `LLM_MODEL`: model for report
- `GROQ_KEY`: Groq API key, only needed for `groq`
- `DISCORD`: Discord webhook URL, nothing is posted if it is empty
- `RETENTION`: meeting recordings are deleted after this many days
