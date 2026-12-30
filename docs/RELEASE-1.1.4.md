### Changes since v1.1.3

**Setup works with an EXE from the browser.** Windows marks files that a browser saved. With such an EXE the setup stopped at the build tools with a message about a "network location". This affected v1.0.21 to v1.1.3. It works now, and you do not need to unblock the file.

**A virus scanner no longer ends the setup** when it looks at new build tools for a moment. Setup tries for up to ten seconds to put them in place.

**A second start no longer takes the memory card away.** Whoever started the game again while it was already running got a second window. That window had no memory card, so nothing played there could be saved. Now the second start says that the game is already running.

**On Windows, ending the program ends everything with it.** Whoever ended only the EXE in the Task Manager left the setup or the game running in the background. Now they end together with it.

Setup does not build the game again after an update from v1.1.3. Your memory card, keys and settings stay.

This is a desktop update. [Android v1.1.0](https://github.com/PipeKnight/toca-race-driver-2/releases/tag/v1.1.0) is unchanged.
