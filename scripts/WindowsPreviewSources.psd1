@{
    SetupRevision = 1
    Backend = @{
        File = 'ps2-native-recomp-v0.0.5.zip'
        SHA256 = 'CC2C7478463A967A80D058FEAC9359EFCE74683AEE8805E5E8FA4AD1C8C84CD0'
        Directory = 'ps2-native-recomp-0.0.5'
    }
    Patch = 'ps2-native-recomp-v0.0.5-windows-setup.patch'
    Disc = @{
        Size = 4687331328L
        SHA256 = '98B1B77992F7B091B99129060E35E515903ED91FA5ED68007D51038F8AF43BDC'
        ElfSHA256 = '64457F06EF5331E2627E14B694607FBED9D455F263A3D9E614B69490AF4B6CEB'
    }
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
