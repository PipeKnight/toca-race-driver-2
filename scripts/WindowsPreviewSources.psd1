@{
    SetupRevision = 4
    LinuxName = 'RaceDriver2Recomp'
    GameTitle = 'TOCA Race Driver 2'
    GameArchive = 'RD2'
    GamePrefix = 'rd2'
    Backend = @{
        File = 'ps2-native-recomp-66b45270e204a3ab83f134ead6c286b1915c12f9.zip'
        Repository = 'PipeKnight/ps2nr'
        SHA256 = '0A9930C0A1D1FB683AF36698432BFC218C8C9FF83CA029433C1B62D76EC08584'
        Directory = 'ps2-native-recomp-66b45270e204a3ab83f134ead6c286b1915c12f9'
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
