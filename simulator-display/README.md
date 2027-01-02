# Separate simulator display

The simulator host runs a separate Xorg display on `:1` with the RTX 3090. The installed
systemd services start Xorg, Openbox, and loopback VNC at boot. Connect through
an SSH tunnel from the Mac over an approved network or VPN.

## Local connection settings

Configure this SSH alias on each client in its private `~/.ssh/config`.
Use the actual SSH name and account supplied by your administrator.

```sshconfig
Host tmrl-simulator
    HostName simulator.example.org
    User operator
```

Keep institution-specific VPN instructions, cluster login details, and
approved network routes in a private site file. An ignored
`simulator-display/connections.local.md` is one option. The SSH commands
below use the alias from your SSH config. Store credentials separately
outside the checkout.

## Connect from the Mac or reconnect

Losing Wi-Fi can break the SSH tunnel. The desktop, VNC server, and game
keep running on the simulator host when only the Mac disconnects.

1. If Screen Sharing is stuck at **Reconnecting…**, close the viewer window.
   Confirm Wi-Fi is working and connect to the approved network or VPN.
2. If the original SSH terminal is still open with no shell prompt, test the
   tunnel in a second Mac terminal. If the shell prompt is back or you have no
   tunnel yet, go to step 3.

   ```bash
   nc -v -G 3 -w 5 127.0.0.1 5901
   ```

   A line starting with `RFB` comes from the simulator host's VNC server. If you see it,
   skip to step 4. If `nc` exits without that line or reports an error, go
   to step 3. A local `succeeded` message alone only confirms something
   accepted the connection on your Mac. Press **Ctrl+C** in the second window
   if `nc` stays open.
3. Start a fresh tunnel. If the original SSH command is still running, press
   **Ctrl+C** in its window first. Then run this on the Mac.

   ```bash
   ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5901:127.0.0.1:5901 tmrl-simulator
   ```

   `-N` runs SSH without opening a remote shell. `-L` forwards the Mac's local
   port 5901 to the simulator host's local port 5901. `ExitOnForwardFailure=yes` makes SSH exit
   if it can't set up the local listener. Leave this terminal open. If needed,
   repeat the test in step 2.
4. In the Mac's **Screen Sharing** app, open the saved **Simulator :1** connection
   or enter `vnc://127.0.0.1:5901`. Use the VNC password if prompted.
   If the tunnel returns `RFB` and the viewer still hangs, quit Screen Sharing
   with **Command+Q**, reopen it, and enter the address directly.

### What SSH output means

Add `-v` after `ssh` to see debug logs, then run the `nc` test while watching
the tunnel window.

| Output | Meaning and next step |
| --- | --- |
| Quiet window with no shell prompt | Normal for `ssh -N` after login. Use the `nc` test to confirm the tunnel reaches VNC. |
| `debug1:` logs, then `Local forwarding listening on 127.0.0.1 port 5901` | SSH created the listener on your Mac. Leave the window open and test it with `nc`. |
| `Address already in use` or `Could not request local forwarding` | Port 5901 on the Mac may already be occupied by the old tunnel. Test it first. If it's stale, stop it and retry. |
| `channel … open failed: connect failed: Connection refused` | SSH reached the simulator host, but the connection to port 5901 on the simulator host was refused. Run the [VNC checks on the simulator host](#check-vnc-on-the-simulator-host). |
| `closed by remote host` or `Broken pipe` | The SSH session ended. Confirm GlobalProtect is connected and start a fresh tunnel. |

### Check VNC on the simulator host

Use a separate SSH shell or a terminal on the simulator host if the rebuilt tunnel still
cannot reach VNC.

```bash
systemctl is-active tmrl-display-xorg tmrl-display-desktop tmrl-display-vnc
ss -ltn '( sport = :5901 )'
journalctl -b -u tmrl-display-vnc -u tmrl-display-xorg --no-pager -n 60
```

Expect all three services to be active and VNC to be listening on loopback.
If Xorg and Openbox are active but VNC is inactive or failed, read the
journal, then run `sudo systemctl start tmrl-display-vnc` and recheck the
listener. If the listener is healthy, return to the Mac tunnel test. If Xorg
or Openbox is down, check the display services before retrying the viewer.

## Shut down

### Disconnect the Mac and leave the simulator host running

Close the Mac Screen Sharing window, then press **Ctrl+C** in the Mac
Terminal window running the `ssh -N` tunnel. Any separate SSH shell can be
closed with `exit`. The desktop, game, and training processes running in
tmux on the simulator host continue. Use the [reconnect steps](#connect-from-the-mac-or-reconnect)
when you want to check on them again.

### Stop the simulation and training on the simulator host

Keep Screen Sharing open until you have closed Trackmania and Steam. In a
separate SSH shell on the simulator host, run `tmux list-sessions` and identify the sessions
for your run. The names below are from the simulator host baseline.

1. If training is active and you want to resume it later, keep the worker and
   relay running until the trainer log reports `saved checkpoint in` for the
   epoch you want to keep. Stop the trainer immediately after that save.
   Updates since the last completed checkpoint will need to be rerun.
2. Stop the remaining processes with **Ctrl+C** in their tmux panes. For
   the baseline sessions, run only the commands for sessions that exist.

   ```bash
   tmux send-keys -t '=tmrl-sac-trainer' C-c
   tmux send-keys -t '=tmrl-sac-worker' C-c
   tmux send-keys -t '=tmrl-sac-relay' C-c
   tmux send-keys -t '=tmrl-sac-gpu' C-c
   ```

   For a standalone smoke test, use
   `tmux send-keys -t '=tmrl-rollout-smoke' C-c` instead. Check
   `tmux list-sessions` again so you can catch any process still winding
   down. If the relay used the baseline port, confirm its listener is gone
   with `ss -ltn '( sport = :55555 )'`. Keep the run directory and logs
   for resuming or comparing results.
3. Exit Trackmania and quit Steam from their menus in Screen Sharing.
   Close Screen Sharing and stop the Mac tunnel with **Ctrl+C**. If you
   also want to shut down the dedicated display and VNC for this boot, run
   `sudo systemctl stop tmrl-display-xorg` from the separate SSH shell. This
   also stops Openbox and VNC. The service will start again at the next
   boot. Exit the remaining SSH shell when finished.

## Start the display and VNC at boot

Copy [the example display profile](boot/site.example.json) to
`simulator-display/boot/site.local.json` or keep it outside the checkout.
Set the host short name, unprivileged account, absolute runtime directory,
and NVIDIA PCI address (from `lspci -D`). The examples below use the default
prefix `tmrl-display` and runtime directory `~/TMRL/tmrl-runtime`.
An existing installation can keep its service prefix and runtime directory.
Use those values in the commands below.

For a new display, create private credentials as the configured worker user:

```bash
install -d -m 700 ~/TMRL/tmrl-runtime
touch ~/TMRL/tmrl-runtime/Xauthority
chmod 600 ~/TMRL/tmrl-runtime/Xauthority
xauth -f ~/TMRL/tmrl-runtime/Xauthority add :1 . "$(mcookie)"
x11vnc -storepasswd ~/TMRL/tmrl-runtime/vnc.pass
chmod 600 ~/TMRL/tmrl-runtime/vnc.pass
```

With those files in place, review the profile and run on the simulator host:

```bash
cd ~/TMRL/tmrl
sudo bash simulator-display/boot/install.sh simulator-display/boot/site.local.json
systemctl is-enabled tmrl-display-xorg.service
```

The installer enables the boot services for the next start of
`graphical.target`. The installer does not restart an active display.
The root Xorg unit uses a root-owned copy of the Xorg configuration and
Xauthority. If you rotate the X11 cookie, rerun the installer to refresh that
copy. The device rules grant the worker user access to the RTX 3090 render
node, `uinput`, and the virtual Xbox 360 controller's event node. A new
controller gets the rule when the worker creates it.

After the next reboot, verify the services before launching Steam:

```bash
systemctl is-active tmrl-display-xorg tmrl-display-desktop tmrl-display-vnc
journalctl -b -u tmrl-display-xorg -u tmrl-display-desktop -u tmrl-display-vnc --no-pager -n 80
DISPLAY=:1 XAUTHORITY=~/TMRL/tmrl-runtime/Xauthority glxinfo -B
ss -ltn '( sport = :5901 )'
getfacl /dev/uinput
# Check the GPU render node under /dev/dri/by-path for the PCI address in your profile.
```

Expect the NVIDIA RTX 3090 renderer and TCP 5901 bound to loopback. Reconnect
from the Mac and launch Steam on `:1` from a terminal on the simulator host.

```bash
DISPLAY=:1 XAUTHORITY=~/TMRL/tmrl-runtime/Xauthority steam
```

Steam and Trackmania sign-in and map selection are interactive.

To disable automatic startup, run `sudo systemctl disable tmrl-display-xorg`.
After closing Steam and Trackmania, `sudo systemctl stop tmrl-display-xorg`
stops all three boot services.

## Verify telemetry and the rollout session

OpenPlanet's signed `TMRL_GrabData` v0.3 is in
[TMRL's official resources archive](https://github.com/trackmania-rl/tmrl/releases/download/v0.6.0/resources.zip).
It replaces the older v0.2 copy that stalls at its deprecated `CanRead()` call.
On the simulator host, the installed v0.3 is also cached under
`~/TmrlData/resources/Plugins/TMRL_GrabData.op`. To restore it in the current
Proton prefix:

```bash
plugins=~/.steam/debian-installation/steamapps/compatdata/2225070/pfx/drive_c/users/steamuser/OpenplanetNext/Plugins
install -m 644 ~/TmrlData/resources/Plugins/TMRL_GrabData.op "$plugins/"
```

Load the local race and restart the OpenPlanet script engine from its
Developer menu. Close the overlay with **F3**.

Use the stock image preset with `VIRTUAL_GAMEPAD` enabled, load `tmrl-test`,
and keep the car visible in the default camera. Start the standalone worker
from a shell on the simulator host:

```bash
tmux new-session -d -s tmrl-rollout-smoke 'cd "$HOME/TMRL/tmrl" && export DISPLAY=:1 XAUTHORITY="$HOME/TMRL/tmrl-runtime/Xauthority" && exec "$HOME/TMRL/.venv/bin/python" -u simulator-display/rollout_smoke.py >> "$HOME/TMRL/tmrl-runtime/rollout-smoke.log" 2>&1'
tail -f ~/TMRL/tmrl-runtime/rollout-smoke.log
```

Once episodes are being logged, record the worker PID with
`tmux display-message -p -t tmrl-rollout-smoke '#{pane_pid}'`. Close Screen
Sharing and stop the Mac SSH tunnel. Give the worker time to log another
episode, then reconnect the tunnel and viewer. Confirm the same worker PID,
episodes logged during the gap, and a game window that is still usable.
Stop the smoke test with `tmux send-keys -t tmrl-rollout-smoke C-c` and keep
the log on the simulator host.

## Run the simulator host baseline

Keep both Trackmania and the worker on `:1`. In Trackmania, open the map
through **Create → Track Editor → Edit a Track → My Local Tracks → My Maps**.
Click the green flag in the editor to enter the validation race, then press
**1** for the default chase camera. Start with `tmrl-test`.

```bash
cd ~/TMRL/tmrl
export DISPLAY=:1 XAUTHORITY="$HOME/TMRL/tmrl-runtime/Xauthority"
../.venv/bin/python -m tmrl --check-environment
```

Check for a four-frame observation stack and a stream of finite rewards, then
press **Ctrl+C**. Refocus Trackmania. Run the stock pretrained test and press
**Ctrl+C** after confirming that the car drives. Then record a bounded
worker-only benchmark.

```bash
../.venv/bin/python -m tmrl --test
../.venv/bin/python -u simulator-display/baseline_probe.py --episodes 3
```

The probe runs the stock CPU policy and reports capture median and p95, rtgym
timing, and steps and elapsed time per episode. Sample GPU utilization and
memory with `nvidia-smi`. Use **Ctrl+F11** in Trackmania to show or hide its
FPS counter. Take FPS readings under the same viewer conditions for both
trials. [Trackmania FPS shortcut](https://www.trackmania.com/index.php/news/7444?lang=en)

The stock `--benchmark` command also opens a relay connection. For that
cross-check, run `../.venv/bin/python simulator-display/local_relay.py` in a
separate terminal with the pretrained config, then run:

```bash
../.venv/bin/python -m tmrl --benchmark --config '{"benchmark": true}'
```

Once it prints the timing results, close the benchmark and relay before
switching maps.

For fresh training, load `tmrl-train` the same way. Use a private run directory
with its own `config/config.json`, `reward/reward.pkl`, `weights`,
`checkpoints`, and `dataset`. Set `TMRL_DATA_DIR` to this directory for
each training process. The simulator host trial uses the shipped reward, a fresh run
name, CPU inference, CUDA training, and localhost clients. Keep the three
processes in separate tmux sessions and redirect each log to the run directory.

```bash
../.venv/bin/python simulator-display/local_relay.py
../.venv/bin/python -u -m tmrl --trainer
../.venv/bin/python -u simulator-display/baseline_probe.py --connected --episodes 40
```

Run those commands in order and verify the relay listener binds to
`127.0.0.1` before starting the clients. The connected probe collects stock
training episodes, sends samples, and accepts weight updates between episodes.
To test resume, wait for the trainer to finish saving an epoch before stopping
it. Relaunch the trainer with the same run directory and an epoch limit above
the saved epoch. Keep the same relay and worker running through the restart.

The simulator host trial artifacts are under
`~/TMRL/tmrl-runtime/baseline-section2`. The fresh run is
`local-sac` inside that directory. Its short checkpoint test used two
rounds of 200 updates per epoch and increased the epoch limit from two to
three for the restart.

For the split trial, follow the [Steam Deck worker setup](STEAM_DECK.md).
