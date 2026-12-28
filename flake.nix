{
  description = "ha-v3x development environment";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs =
    { nixpkgs, ... }:
    let
      systems = [
        "aarch64-darwin"
        "x86_64-linux"
      ];
    in
    {
      formatter = nixpkgs.lib.genAttrs systems (system: nixpkgs.legacyPackages.${system}.nixfmt);
      devShells = nixpkgs.lib.genAttrs systems (
        system:
        let
          pkgs = import nixpkgs { inherit system; };
        in
        {
          default = pkgs.mkShell {
            packages = with pkgs; [
              python314
              uv
              ffmpeg-headless
              git
              gh
              jq
              just
              resvg
              editorconfig-checker
              markdownlint-cli2
              yamllint
              prettier
              nixfmt
              statix
              deadnix
              actionlint
              commitlint
            ];

            NODE_PATH = "${pkgs.commitlint}/lib/node_modules/@commitlint/root/node_modules";

            UV_PYTHON = "${pkgs.python314}/bin/python3.14";
            UV_PYTHON_DOWNLOADS = "never";

            # PyTurboJPEG loads its native library at runtime. Manylinux wheels
            # also need the compiler runtime on NixOS.
            DYLD_LIBRARY_PATH = pkgs.lib.optionalString pkgs.stdenv.hostPlatform.isDarwin (
              pkgs.lib.makeLibraryPath [ pkgs.libjpeg_turbo ]
            );
            LD_LIBRARY_PATH = pkgs.lib.optionalString pkgs.stdenv.hostPlatform.isLinux (
              pkgs.lib.makeLibraryPath [
                pkgs.stdenv.cc.cc.lib
                pkgs.libjpeg_turbo
              ]
            );

            shellHook = ''
              # Let uv resolve each project's own .venv.
              export VIRTUAL_ENV="$PWD/.venv"
              # Keep Nix's uv ahead of Home Assistant's transitive uv dependency.
              export PATH="${pkgs.uv}/bin:$VIRTUAL_ENV/bin:$PATH"
            '';
          };
        }
      );
    };
}
