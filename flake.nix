{
  description = "ha-v3x development environment";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs = { nixpkgs, ... }:
    let
      systems = [ "aarch64-darwin" "x86_64-linux" ];
    in
    {
      devShells = nixpkgs.lib.genAttrs systems (system:
        let
          pkgs = import nixpkgs { inherit system; };
        in
        {
          default = pkgs.mkShell {
            packages = with pkgs; [ python314 uv git gh jq ];

            UV_PYTHON = "${pkgs.python314}/bin/python3.14";
            UV_PYTHON_DOWNLOADS = "never";

            # Manylinux wheels need the compiler runtime on NixOS.
            LD_LIBRARY_PATH = pkgs.lib.optionalString pkgs.stdenv.hostPlatform.isLinux
              (pkgs.lib.makeLibraryPath [ pkgs.stdenv.cc.cc.lib ]);

            shellHook = ''
              export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
              export VIRTUAL_ENV="$UV_PROJECT_ENVIRONMENT"
              # Keep Nix's uv ahead of Home Assistant's transitive uv dependency.
              export PATH="${pkgs.uv}/bin:$VIRTUAL_ENV/bin:$PATH"
              if ! uv sync --locked; then
                echo "Dependency synchronization failed; fix the error before continuing." >&2
                exit 1
              fi
            '';
          };
        });
    };
}
