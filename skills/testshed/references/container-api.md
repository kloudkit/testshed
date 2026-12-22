# Container API

Every container TestShed gives you, from `shed`, `shed_deferred`, `docker_sidecar` or
`shed_attach`, has the same helpers.
The image needs the tools they call: a shell, `test`, `ls`, `stat`, `tr`, `cat`
and `tail`.

## `execute`

```python
shed.execute("echo hello")                  # "hello": output, trailing newline stripped
shed.execute(["echo", "hello world"])       # a list is quoted for you
shed.execute("whoami", user="nobody")       # another user; user=None for the image's own
shed.execute("pwd", workdir="/srv")
shed.execute("echo $HOME", envs={"HOME": "/x"})

shed.execute("set -o pipefail; cat /etc/os-release | head -1", shell="bash")
shed.execute("print -r -- $ZSH_VERSION", shell="zsh -li")   # login, interactive zsh
```

- Commands run through a shell: `shell=` *(a command that may carry flags)*, else the
  `exec` default shell, else `sh`. So `$VAR`, pipes, `&&` and globs work and expand inside
  the container.
- Leaving `user` out runs as the `exec` default user; `user=None` as the image's own.
- A list is quoted with `shlex.join` before the shell sees it; a string runs as written.
- A non-zero exit fails the test with the command's error output and no Python traceback.
  With `--shed-container-logs`, the container's logs are printed too.
- `check=False` returns a `Result` instead of failing. Use it to expect a failure, and
  instead of `; echo exit=$?`, `|| true` or `2>&1` to read an exit code or stderr:

```python
def test_status(shed):
  result = shed.execute("grep -q nope /etc/hostname", check=False)

  assert result.exit_code == 1                  # also .ok, .stdout, .stderr, .output, .failure
  assert shed.execute("echo w >&2", check=False).stderr == "w"
```

- `Result` streams lose their trailing newline, and `stderr` is kept on success too.
  `output` is stdout and stderr joined with a newline, and `failure` is the error a failed
  command reports. A missing container still fails.
- `stdin=` *(text or bytes)* is written to the command's stdin, which then closes, like
  `subprocess.run(input=...)`. A detached command has no stdin, so `stdin` with
  `detach=True` raises `ValueError`:

```python
shed.execute("cat", stdin="a\nb")                     # "a\nb"
shed.execute(["app", "serve", "--stdio"], stdin=frames) # a stdio server reads to EOF
```

## `fs`

```python
shed.fs.exists("/etc/hostname")               # bool
shed.fs.ls("/etc")                            # tuple of names; hidden=True adds dotfiles
shed.fs.ls("/opt/ext/xml-*/server")           # globs expand; spaces, $ and ' stay quoted
shed.fs("/etc/passwd")                        # text; same as shed.fs.text(...)
shed.fs.bytes("/etc/hostname")
shed.fs.json("/app/config.json")              # parsed
shed.fs.yaml("/app/manifest.yaml")            # parsed
shed.fs.toml("/app/pyproject.toml")           # parsed
shed.fs.mode("/etc/hostname")                 # "644"
shed.fs.owner("/etc/hostname")                # "root"
shed.fs.group("/etc/hostname")                # "root"
shed.fs.writable("/tmp", user="nobody")       # bool, as the command's user
```

`text`, `bytes`, `json`, `yaml` and `toml` copy the file out of the container, so they read paths
the container's user can't.
`exists`, `ls`, `mode`, `owner`, `group` and `writable` run commands as the container's user.

## `proc`

```python
shed.proc.running("nginx")                    # bool
shed.proc.pids("nginx")                       # tuple of PIDs
shed.proc.cmdline("nginx")                    # command line of the first match
shed.proc.cmdline(42)                         # or of a PID
shed.proc.pids("sleep infinity", full=True)   # match the command line
shed.proc.environ()                           # dict, environment of PID 1
shed.proc.environ(42)                         # another PID
shed.proc.environ("node", full=True)          # the first match
```

Names match the kernel's process name exactly, cut at 15 characters.
`full=True` on `pids`, `running`, `cmdline` and `environ` matches the command line, as
`pgrep -f` does. PIDs come lowest first.
`cmdline` and `environ` take a PID or a name, and raise `LookupError` when no process
matches the name.
`environ` reads `/proc/<pid>/environ`, which holds nothing usable for a process that rewrites
its own title *(nginx does)*; read another PID, or `env()` for the exec environment.

## The Container Itself

- **`ip()`:** the container's address on the session's network, for other containers.
- **`whoami()`:** the user commands run as.
- **`wait(check=None, timeout=..., message=...)`:** re-run the container's probe mid-test,
  wait for another probe, or retry a function until it returns something truthy;
  `message` says what failed to happen *(see [probes](probes.md#wait-mid-test))*.
- **`http_status(url, *curl_args, timeout=10)`:** run curl inside the container and return
  the HTTP status, `0` when nothing answered; `timeout` is curl's `--max-time`. Use it
  instead of `curl -w '%{http_code}'`; extra arguments go to curl *(`"-k"`, `"-H"`, …)*.
- **`env()` / `env(name)`:** the environment commands see *(dict, or one value, `None` when
  unset)*, including what the shell's profile exports. Use it instead of `echo $VAR`.
- **`logs()`:** the container's output so far, as one string.
- **`name`, `id`, `state`, …:** anything else goes to the python-on-whales container.
- **`wrapped`:** the python-on-whales container itself, with its exact type.

## Assert on Logs

`logs()` returns what the container printed so far.
A line that appears after the probe passed may not be there yet, so gate the container on it:

```python
from kloudkit.testshed import LogProbe, shed_config


@shed_config(probe=LogProbe(r"==> Worker started"))
def test_worker_starts(shed_deferred):
  container = shed_deferred()

  assert "queue: default" in container.logs()
```

Strip colour codes before comparing when the image prints ANSI output.
