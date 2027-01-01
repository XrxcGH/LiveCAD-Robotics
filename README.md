# Live CAD robotics kit

An optional add-on to [Live CAD](https://github.com/XrxcGH/LiveCAD) for teams that build student competition robots. It is written for mentors and other adults.

## What is in it

- Four motors (Kraken X60, NEO, goBILDA 5203 at 312 rpm, and REV HD Hex) as simple shapes with their mass and order line, a cutter for their mounting holes, and the numbers for a simulation. REV has discontinued the NEO in the kit (REV-21-1650).
- Drive math: surface speed, torque at a current, arm torque, chain, and belt.
- A rounded hex for shafts and bores.
- Size, motor, and servo count checks for the 2026-2027 season of one program, from the dated data file in `skills/robot-kit/kit/robotkit/rules/`. The Kraken X60 and the NEO are not on that season's motor list.

## Install

```
claude plugin install live-cad-robotics --marketplace XrxcGH/LiveCAD
```

It installs Live CAD too. If you already have Live CAD's marketplace, run these instead:

```
claude plugin marketplace update livecad
claude plugin install live-cad-robotics@livecad
```

Then start a new session, or run `/reload-plugins`. In the desktop app: select **+** next to the prompt box, then **Plugins**, add the marketplace `XrxcGH/LiveCAD` if it is not there, and add the plugin. If the plugin is not in the list, update the marketplace first.

Claude copies the kit into your project folder, so the model also builds for a teammate without the plugin.

If you do not install it, it costs you nothing: no download, no tokens, and no time.

### Updates

**In the desktop app, update by hand.** The app turns off automatic updates for the sessions that it starts, so a switch in Claude Code does not help there. Run both commands in a terminal, then start a new session:

```
claude plugin marketplace update livecad
claude plugin update live-cad-robotics@livecad
```

**In a terminal, updates can come by themselves** once you turn them on: start `claude`, enter `/plugin`, open the **Marketplaces** tab, select **livecad**, and turn on auto-update. This covers Live CAD and this add-on. Claude Code then looks for a new version on GitHub some minutes after your first message, and the next session uses it. We have not tested this way ourselves.

## What it does not do

- It does not say that a robot is legal. A check is an aid, and the official manual and the inspector decide. Rules change during a season.
- It does not check weight, battery, wiring, or any rule beyond those listed above.
- It ships no vendor CAD. The shapes are this kit's own envelopes.
- The copy in a project does not update itself.

## Report a wrong number

Open an [issue](https://github.com/XrxcGH/LiveCAD-Robotics/issues) with the number, what it should be, and a link to the maker's page or the manual that says so.

## License

[Apache-2.0](LICENSE). Vendor names and part numbers belong to their owners. No vendor endorses this.
