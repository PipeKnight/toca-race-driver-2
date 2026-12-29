@{
    SetupRevision = 4
    LinuxName = 'RaceDriver2Recomp'
    GameTitle = 'TOCA Race Driver 2'
    GameArchive = 'RD2'
    GamePrefix = 'rd2'
    Backend = @{
        File = 'ps2-native-recomp-670a54a584f1c17ad9d5a79dc198b5431f2ef1e9.zip'
        Repository = 'PipeKnight/ps2nr'
        SHA256 = '561CA7D1C3A16802C4695D0D2782102F2A0BEBABE4CFAF7EF4029AE61F6585F2'
        Directory = 'ps2-native-recomp-670a54a584f1c17ad9d5a79dc198b5431f2ef1e9'
    }
    Chd = @{
        File = 'libchdr-v0.3.0.tar.gz'
        Url = 'https://codeload.github.com/rtissera/libchdr/tar.gz/93d8c239ff0d4e8d7722985992649fce12d2463b'
        SHA256 = 'F38FB1B3E907C8927271A57AD6E3C02347EAA2D5803F910880B4B3C3021B3657'
        Directory = 'libchdr-93d8c239ff0d4e8d7722985992649fce12d2463b'
    }
    Patches = @()
    DependencyArchives = @(
        'busybox-w64u-FRP-6075-g169694ebd.exe'
        'cmake-4.4.4-windows-x86_64.zip'
        'dxc_2026_09_29.zip'
        'llvm-mingw-20260908-ucrt-x86_64.zip'
        'MinGit-2.56.0.2-64-bit.zip'
        'ninja-win.zip'
        'python-3.13.16-embed-amd64.zip'
        'SDL2-devel-2.32.10-mingw.zip'
        'wgpu-windows-x86_64-gnu-release.zip'
    )
}
