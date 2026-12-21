{
  description = "Offline CLI for conventional-commit release notes, CHANGELOG.md, and next semver tag";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forAllSystems = nixpkgs.lib.genAttrs systems;
    in
    {
      packages = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          relnote = pkgs.python3Packages.buildPythonApplication {
            pname = "relnote";
            version = "0.3.8";
            pyproject = true;
            src = ./.;
            build-system = [ pkgs.python3Packages.setuptools ];
            # Zipapp tests need /usr/bin/env, and one docs test needs this
            # clone's git history. Neither is present in the Nix sandbox.
            # ci.yml already runs python3 -m unittest discover -s tests -v.
            doCheck = false;
            makeWrapperArgs = [
              "--prefix"
              "PATH"
              ":"
              (pkgs.lib.makeBinPath [ pkgs.git ])
            ];
            meta = {
              description = "Offline CLI for conventional-commit release notes, CHANGELOG.md, and next semver tag";
              homepage = "https://github.com/loki-inu/relnote";
              license = pkgs.lib.licenses.mit;
              mainProgram = "relnote";
            };
          };
        in
        {
          inherit relnote;
          default = relnote;
        }
      );

      apps = forAllSystems (system: {
        default = {
          type = "app";
          program = "${self.packages.${system}.default}/bin/relnote";
        };
      });

      devShells = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
        in
        {
          default = pkgs.mkShell {
            packages = [
              pkgs.python3
              pkgs.git
            ];
          };
        }
      );
    };
}
