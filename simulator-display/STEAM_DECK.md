# Steam Deck worker setup

Run Trackmania and the CPU rollout worker on the Deck. the simulator host runs the relay
and CUDA trainer for the split trial. First verify local driving on the Deck
so game and input issues can be resolved before adding the network connection.

## 1. Start Trackmania in Desktop Mode

1. From the Deck's Home screen, press the physical **STEAM** button and choose
   **Power → Switch to Desktop**. Open Konsole on the Deck. Start Steam and
   install Trackmania, app ID `2225070`. Choose **Play** on the Deck, finish
   Ubisoft sign-in, and leave it windowed. Use Proton Experimental if the
   default compatibility tool fails. Record which Proton version works.

   Remote Play can show and control the game from the simulator host while the Deck hosts
   it. The worker still runs on the Deck to capture the local game window and
   receive telemetry. End the stream before measuring rollout timing.
2. In the Deck's own desktop terminal, check the session and the X11 tools.

   ```bash
   printf 'Session=%s DISPLAY=%s\n' "$XDG_SESSION_TYPE" "$DISPLAY"
   command -v xdotool
   xdotool search --onlyvisible --name '^Trackmania$'
   ```

   Run each command on its own line without a trailing backslash.
   `Session=wayland DISPLAY=:0` is fine for this check. A numeric window ID
   confirms window discovery. The environment checker in section 3 verifies
   actual frame capture. If the search is empty, relaunch Trackmania locally,
   keep it visible, and retry with
   `xdotool search --onlyvisible --name 'Trackmania'`. If `xdotool` is
   missing, use your approved SteamOS package workflow. If the running game
   remains invisible, try an X11 desktop session if SteamOS offers one.

### Install Openplanet

1. Press **F3** in Trackmania. If the Openplanet overlay opens, continue to
   section 2. Otherwise, use **Steam → Trackmania → Manage → Browse local
   files** to locate the directory containing `Trackmania.exe`, then quit
   Trackmania.
2. Install **Protontricks** from Discover and download the **Openplanet for
   Trackmania** installer. If the game path includes a hidden folder such as
   `.local`, open **Protontricks** from the desktop application menu. Select
   **Trackmania (2225070) → Select the default wineprefix → Run winecfg**.
   In **Drives**, enable **Show dot files**, click **Apply → OK**, and close
   Protontricks.
3. In Dolphin, right-click the downloaded Openplanet `.exe` and choose
   **Open With → Protontricks Launcher**. Select **Trackmania (2225070)**.
   This launches the installer in Trackmania's Proton environment.
4. In the installer, select **the directory containing `Trackmania.exe`**.
   If you see a separate `Installer` subfolder, stay in the game directory.
   For a path starting with `/home/deck/.local/`, look under
   `Z:\home\deck\.local\` in the installer. Use the rest of the path you
   found with **Browse local files**.
5. Relaunch Trackmania and press **F3** to confirm the Openplanet overlay
   opens. If it doesn't, check for `Openplanet.dll` and `dinput8.dll`
   alongside `Trackmania.exe` to confirm the installer put them there.

[Valve Desktop Mode instructions](https://help.steampowered.com/en/faqs/view/69e3-14af-9764-4c28) · [Protontricks on Flathub](https://flathub.org/en/apps/com.github.Matoking.protontricks) · [Openplanet download](https://openplanet.dev/download) · [TMRL Linux installation](../readme/install_linux.md)

## 2. Install TMRL and load the shipped assets

Use the same TMRL revision as the simulator host. The baseline uses upstream v0.7.1,
commit `10266a7`. Install `uv` using its user-level installation instructions.
In Konsole, run:

```bash
mkdir -p ~/TMRL
cd ~/TMRL
git clone https://github.com/trackmania-rl/tmrl.git
git -C tmrl checkout 10266a7
uv venv --python 3.10 .venv
uv pip install --python .venv/bin/python --index-url https://download.pytorch.org/whl/cpu torch
uv pip install --python .venv/bin/python -e ./tmrl
.venv/bin/python -m tmrl --install
```

If you already cloned your fork, reuse that checkout if it contains
`10266a7` and check out that commit for this trial. Check dependency versions
before reusing an existing environment. the simulator host used rtgym `0.16`, tlspyo `0.3.0`, and
vgamepad `0.2.0`. Save `uv pip freeze --python .venv/bin/python` with the
trial logs so any differences can be accounted for.

[uv installation](https://docs.astral.sh/uv/getting-started/installation/) · [PyTorch CPU wheels](https://download.pytorch.org/whl/cpu/torch/)

For a default internal Steam library, the Proton user directory is below.
For a microSD library, use the `steamapps` directory on that library instead.
Check that this is the prefix created by the Trackmania launch.

```bash
tm_prefix="$HOME/.steam/steam/steamapps/compatdata/2225070/pfx/drive_c/users/steamuser"
ls "$tm_prefix/OpenplanetNext"
```

With Trackmania closed, install the signed telemetry plugin and the two local
maps. Use the plugin v0.3 from TMRL's v0.6.0 resource archive.
```bash
mkdir -p "$tm_prefix/OpenplanetNext/Plugins" "$tm_prefix/Documents/Trackmania/Maps/My Maps"
install -m 644 ~/TmrlData/resources/Plugins/TMRL_GrabData.op "$tm_prefix/OpenplanetNext/Plugins/"
install -m 644 ~/TmrlData/resources/tmrl-{test,train}.Map.Gbx "$tm_prefix/Documents/Trackmania/Maps/My Maps/"
```

Use the shipped image preset in `~/TmrlData/config/config.json`. Confirm
`RUN_NAME` is `SAC_4_imgs_pretrained`, `CUDA_INFERENCE` is `false`,
`VIRTUAL_GAMEPAD` is `true`, and the environment is `TM20IMAGES`, with four
64×64 grayscale frames and a 50 ms step. Keep the shipped reward file and the
pretrained `.tmod` installed.

[Official TMRL resources](https://github.com/trackmania-rl/tmrl/releases/download/v0.6.0/resources.zip) · [Signed plugin update](https://github.com/trackmania-rl/tmrl/discussions/104)

## 3. Verify gamepad, telemetry, and local driving

Check `/dev/uinput` from Konsole. If the device is missing and you have Deck
administrator access, load it with `sudo modprobe uinput`. If the device
exists but the Deck user lacks write access, grant that user a session ACL
with `sudo setfacl -m "u:$(id -un):rw" /dev/uinput` where `setfacl` is available.
Repeat the check after a reboot. Use an account-specific rule for any later
persistent setup. Launch Trackmania and select **Create → Track Editor →
Edit a Track → My Local Tracks → My Maps → tmrl-test**. Hit the green flag
and press **1** for chase camera. Openplanet's log should list
`TMRL_GrabData` v0.3. Close its overlay with **F3**.

```bash
test -w /dev/uinput && echo 'uinput writable'
cd ~/TMRL/tmrl
mkdir -p ~/TMRL/deck-trial
../.venv/bin/python -u -m tmrl --check-environment 2>&1 | tee ~/TMRL/deck-trial/environment.log
```

During the checker, look for a stream of finite rewards and `imgs(4)`,
then stop it with **Ctrl+C**.

Refocus Trackmania. A standalone command uses the local weights and
requires no network connection to the simulator host.

```bash
../.venv/bin/python -u -m tmrl --test 2>&1 | tee ~/TMRL/deck-trial/pretrained.log
```

Verify the car accelerates and steers without touching the Deck controls.
If telemetry works but the car stays stationary, check whether Proton can
read the virtual Xbox 360 controller's `/dev/input/event*` node and whether
Steam Input is intercepting it. Record the failure before changing any
global input setting.

For comparable timing, copy [`baseline_probe.py`](baseline_probe.py) from
this project to the Deck checkout's `simulator-display/` directory via an
approved file transfer or USB drive. After stopping the stock test, run:

```bash
../.venv/bin/python -u simulator-display/baseline_probe.py --episodes 3 2>&1 | tee ~/TMRL/deck-trial/worker-only.log
```

Record FPS samples with **Ctrl+F11**, the SteamOS and Proton versions, whether
the Deck was docked or on battery, and whether the 50 ms step produced
timeouts. Save one screenshot if useful. [Trackmania FPS shortcut](https://www.trackmania.com/index.php/news/7444?lang=en)

## 4. Connect the Deck worker to the simulator host

Confirm with the department which network path is approved. Test access from
the Deck itself. An option, if permitted, is an SSH port forward from the
Deck to the loopback-only relay on the simulator host. Confirm approved network or VPN
access and successful SSH sign-in first.

Start a fresh split-trial relay and CUDA trainer on the simulator host with a new run name
and isolated checkpoint directory. Use the same observation, reward, batch,
and pacing settings as the simulator host trial. Share only the relay port and its
trial-specific credentials with the Deck over an approved private channel.
Set up the private SSH alias as described in the [display runbook](README.md#local-connection-settings). For relay port `55555`, run on the Deck:

```bash
ssh -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:55555:127.0.0.1:55555 tmrl-simulator
```

Keep that terminal open. In the Deck worker's config, set the same `PORT`
and relay password as the simulator host, `LOCALHOST_WORKER=true`, and
`CUDA_INFERENCE=false`. Preserve a private copy of the Deck's standalone
config before changing it. Use a new worker `RUN_NAME` with no existing
actor file for the fresh comparison. Keep the relay bound to loopback on
the simulator host and the forwarded port bound to loopback on the Deck.

Load `tmrl-train` on the Deck and start the measured worker:

```bash
../.venv/bin/python -u simulator-display/baseline_probe.py --connected --episodes 40 \
  2>&1 | tee ~/TMRL/deck-trial/split-worker.log
```

Compare transitions per second, capture median and p95, timeouts, game FPS,
and CUDA updates per second against the simulator host logs. Confirm the simulator host received
samples, produced finite losses and a checkpoint, and sent weights back to
the Deck. Record any failure to establish the network route separately from
a local game or worker failure.
