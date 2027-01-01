### Changes since v1.1.4

**More CHD images work.** Setup refused disc images that chdman's `createcd` had made, with a message about 2048-byte sectors. It reads them now, as well as those made with `createdvd`. Any other CHD gets a message that says what it is and what to do.

**No more compiling while you drive.** The game moves its graphics work through many small programs. Until now many of them were compiled only when the game first needed them, often in the middle of a race. Setup now finds them on your disc and compiles them beforehand. That takes a few minutes more. If setup cannot prepare every program, it says so and goes on, and the game compiles the rest while you play.

**A failed preparation no longer holds up every start.** If the step that plays the start of the game unseen failed or was interrupted, the game tried it again before every start, for up to 20 minutes. Now it starts at once and compiles the rest while you play. Running the setup again repeats the step. Starts from RecompLauncher were not affected.

**Auto keeps its higher resolution through the first minutes.** While programs are being compiled, the game is slow for another reason than the graphics card. **Auto (2x to 1x)** took that for a slow card, went down to 1x and stayed there until you closed the game. Such moments no longer count.

**The log says what a slow second was spent on.** If the game still stutters, please send the log from the `logs` folder. It names the disc, the graphics card, the compiler or the processor for each slow second.

**Display settings in the game.** Press **F1** and choose **Display settings**: full screen, window size, VSync, less input lag and a line with the speed. Your choice is kept in `keys.ini`. A choice in RecompLauncher or on the command line wins, and its line in the menu is then locked. Less input lag needs a computer with some speed to spare.

**On Windows, setup says how far a download is.** It shows the megabytes every five seconds, names the check of the build tools and says at the start how long the first setup usually takes. A slow connection looked like a program that hangs.

**On Linux, setup works in folders with square brackets,** such as `Games [PS2]`. It also deletes the old build tools once the new ones are in place. They used to stay, about 1.5 GB each time setup had to install them again.

**On Linux and macOS, closing the game now ends its compilers too.** The game translates some code while you play. If you closed it at such a moment, the compilers went on for a while and slowed down the computer.

Setup builds the game once more after this update, so keep the disc image at hand. Your memory card, keys and settings stay.

This is a desktop update. [Android v1.1.0](https://github.com/PipeKnight/toca-race-driver-2/releases/tag/v1.1.0) is unchanged.
