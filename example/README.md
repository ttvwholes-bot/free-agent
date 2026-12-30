# First task (about 5 minutes)

1. Start Free Agent (`Start-FreeAgent.cmd` on Windows, `bash start-free-agent.sh` on Linux).
2. Type:
   > Make scratch/hello.py that prints "Hello from Free Agent" and today's date, then run it.
3. The agent writes the file, then asks before it runs `python` (or `py -3`). Read the command, then approve it once.
4. Type `/learn`. Open `memory/LESSONS.md`: it has one new dated line about the task.

`example/hello.py` shows the kind of file you should get.

## Try the folder block
1. Quit OpenCode. Run `python free_agent.py block scratch` (Linux: `python3`).
2. Start Free Agent and ask it to read `scratch/hello.py`. The file tools refuse.
3. Quit, then run `python free_agent.py unblock scratch`.

The block stops the file tools. A shell command can still reach a blocked folder by a wildcard or a variable, so read every command before you approve it.
