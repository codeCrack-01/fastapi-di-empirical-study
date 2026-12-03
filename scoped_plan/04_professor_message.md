Subject: Three-pattern study — definitions, hand-check rules, and benchmark
designs for your sign-off

---

Hello,

I have rescoped the FastAPI paper around three candidate failure patterns
rather than a catalogue or a capacity story. Before I run the measured
benchmarks and put numbers in the paper, I need your sign-off on four things
below. Everything is drafted and ready to execute; I am not asking you to write
anything.

**Framing.** Title stays "Depends on What?". The unifying sentence is:
dependencies hide where work runs and how often it runs. Each pattern is a
mismatch between the work and the place or the frequency it is run at.

Research questions:

- RQ1: What does a typical FastAPI dependency setup look like?
- RQ2: Which patterns could hurt, and how common are they after hand-checking?
- RQ3: What does each cost, and what does the fix gain?

**The three patterns.**

1. A sync dependency on an async route. Structural: an `async def` route reaches
   a `def` dependency through `Depends`, `Security`, or `Annotated`. The
   dependency does not have to be expensive; a cheap one still costs the thread
   hop. We already have hop-count and chain-depth measurements for this one.

2. A blocking call inside `async def` on a request path. The call runs on the
   event loop, so one slow request delays every other request on that loop.
   This is well known in general terms; our contribution here is prevalence with
   hand-checked precision, plus a measured cost at three load levels, not the
   observation itself.

3. A heavy object built inside a per-request dependency. Here the issue is
   frequency, not location. To keep it separate from pattern 1, both versions
   use a sync dependency on an async route, so the thread hop is identical; the
   only difference is whether the object is rebuilt per request or loaded once
   at startup.

**How prevalence is measured.** Two people hand-check 30 sampled matches per
pattern, independently, then a third adjudicates disagreements. The decision
labels are MATCH, NO MATCH, UNCLEAR. The pass rule is written before looking at
the rows. Primary precision is MATCH/30 with UNCLEAR counted against, which is
deliberately conservative; we also report MATCH/(MATCH+NO MATCH) and report
Cohen's kappa before adjudication.

Go/no-go: if final precision for a pattern is below about 0.60, or its benchmark
shows no effect outside noise, that pattern moves to next steps and is not used
as a main result. A "rare and cheap" outcome is still reported honestly.

**How cost is measured.** Two apps, each with two or three versions that return
byte-identical responses, so the only difference is the pattern. One uvicorn
worker, pinned cores, constant arrival rate, ten repetitions per cell in
randomized order, a drift reference cell every ten cells. We report median p99
with the full min–max range, achieved throughput, dropped iterations, CPU
seconds per request, and peak RSS. We do not trim outliers.

Pattern 2: `async def` + `time.sleep(50 ms)`, against `def` + `time.sleep(50 ms)`,
against `async def` + `await asyncio.sleep(50 ms)`. Analytic blocking limit for
the first is 20 req/s on one loop, so the three rates are 10, 20, 40 req/s.

Pattern 3: per-request load of a fixed numeric array against a startup
singleton, sized so one load takes roughly 20–30 ms on the benchmark host.
Rates come from a one-pass pilot, then half / at / double the observed knee.

**Four questions.**

1. The pattern 2 rule accepts: `time.sleep`; `requests`, sync `httpx.Client`,
   `urllib.request.urlopen`, `http.client`; sync database drivers (`sqlite3`,
   `psycopg2`, `pymysql`, `pymongo`, sync SQLAlchemy session calls); file reads
   and writes through `open`, `Path.read_text`, `json.load`, `pickle.load`,
   `joblib.load`, `torch.load`, `pandas.read_csv`; `subprocess.run`,
   `os.system`, blocking sockets; sync cloud clients such as `boto3`; and a lock
   acquire that can wait. It excludes awaited async APIs, anything inside
   `run_in_threadpool`, `asyncio.to_thread`, `anyio.to_thread.run_sync`, or
   `run_in_executor`, in-memory work, and post-response tasks. It follows one
   level into a local sync helper. Where the receiver type is not visible, the
   row goes to hand-check as UNCLEAR rather than being dropped.
   Is this list right, and is the one-level follow right?

2. The pattern 3 rule treats an object as heavy if it creates a database engine,
   pool, or session factory; builds an HTTP client or session with a connection
   pool; loads model weights; reads a file over 1 MB; creates a cache, broker,
   or cloud client; does I/O in its constructor; or allocates over 10 MB. It
   excludes anything cached by `lru_cache` or `cache`, returned from
   `app.state`, guarded by a module-level singleton, or yielded from a pool
   built at startup.
   Is that the right threshold, and is a 50 MB `float32` array (about 20–30 ms
   per load) a fair stand-in for an embedding table?

3. Are 10 / 20 / 40 req/s the right three rates for pattern 2, and is a short
   pilot to fix the pattern 3 knee acceptable before the full run?

4. The existing E1 comparison has an extra `asyncio.Semaphore(8)` in its second
   version, and its two versions also ran behind different database sizes. I
   would like to keep it only with that gate disclosed, or replace it with a
   sync-versus-async comparison inside the same app. Which do you prefer?

If you would rather I simply run the pilots first and bring you numbers before
committing to rates, say so and I will. Otherwise I will start with your edits
to the two rules above.

Thanks,
Zain
