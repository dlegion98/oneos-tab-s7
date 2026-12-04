# OneOS for the Galaxy Tab S7 (One UI 9 port)

A personal build of [OneOS](https://github.com/fahadalijaved/OneOS) (Apache-2.0) with one device added:
a Galaxy Tab S7 / S7 LTE running a One UI 9 port that reports itself as a Galaxy Tab S9+ (SM-X810).
Not affiliated with or supported by the OneOS project; reports from this build stay off.

Every 3 hours, `.github/workflows/build.yml` checks for a new OneOS release. When there is one it
applies `tools/apply_tab_s7.py`, runs the tests, builds and signs the APK, and publishes a release here
with an `update.json`. OneOS on the tablet reads that file and updates itself, as the normal app does.

Install the APK from the latest release once; it updates itself after that.
If a build fails (usually because upstream changed something the script relies on), GitHub emails you.
