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

The data and the audio are in MongoDB.

## Running it

You need [Git](https://git-scm.com/downloads) and
[Docker Desktop](https://www.docker.com/products/docker-desktop/), open Docker Desktop before
you start. Ports 8000 and 27017 have to be free.

1. Clone the repo and go into it:

   ```sh
   git clone https://github.com/software-students-fall2026/final-project-milkfrog.git
   cd final-project-milkfrog
   ```

2. Make a `.env` file from the example. On macOS or Linux run `cp env.example .env`,
   on Windows run `Copy-Item env.example .env`.

3. Start everything:

   ```sh
   docker compose up --build -d
   ```


4. Go to [http://localhost:8000](http://localhost:8000), click **Register with an invite code**
   and use the code `demo-invite`

### Demo mode

The example `.env` needs no keys. Every upload gets the same made up transcript of four people
and nothing is sent to Discord.

### Real mode

1. Make a free key at [console.groq.com/keys](https://console.groq.com/keys).
2. In your `.env` put the key in `GROQ_KEY`, then set `STT=groq` and `LLM=groq`.
3. In Discord open the settings of a channel, go to **Integrations**, **Webhooks**, make a new
   webhook and put its URL in `DISCORD`.
4. Run `docker compose up -d` again

## Starter data

The database can start empty. To get a meeting of four people with a report, register first and
then run:

```sh
docker compose run --rm -v "./fixtures:/fixtures" web python /fixtures/load.py
```

## Environment variables

They are all in [`env.example`](./env.example) except `MONGO_URI`（ in `compose.yaml`）.

- `MONGO_DB`: name of database
- `SECRET_KEY`: Flask session key
- `INVITE`: code to register
- `SITE`: address of the website, for the link in Discord
- `STT`: `fake` for demo transcript, `groq` for a real one
- `STT_MODEL`: model for transcript
- `LLM`: `fake` for the demo report, `groq` for a real one
- `LLM_MODEL`: model for the report
- `GROQ_KEY`: Groq API key, only needed for `groq`
- `DISCORD`: Discord webhook URL, nothing is posted if it is empty
- `RETENTION`: meeting recordings are deleted after this many days
