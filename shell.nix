{ pkgs ? import <nixpkgs> {} }:

let
  fontPackages = with pkgs; [
    dejavu_fonts
    liberation_ttf
    noto-fonts
  ];
in
pkgs.mkShell {
  packages = with pkgs; [
    python314
    python314Packages.pip
    stdenv.cc.cc.lib
    zlib
    appimage-run
    fontconfig
  ] ++ fontPackages;

  LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
    pkgs.stdenv.cc.cc.lib
    pkgs.zlib
  ];

  FONTCONFIG_FILE = pkgs.makeFontsConf {
    fontDirectories = fontPackages;
  };

  EZDXF_FONT_DIRS = pkgs.lib.concatStringsSep ":" (
    map (pkg: "${pkg}/share/fonts") fontPackages
  );

  shellHook = ''
    export PATH="${pkgs.lib.makeBinPath [
      pkgs.python314
      pkgs.python314Packages.pip
      pkgs.appimage-run
    ]}:$PATH"

    if ! .venv/bin/python -c "import sys" >/dev/null 2>&1; then
      echo "Creating .venv using $(command -v python)..."
      rm -rf .venv
      python -m venv .venv
    fi

    source .venv/bin/activate

    if ! python -c "import ezdxf, pymupdf" >/dev/null 2>&1; then
      echo "Installing Python dependencies from requirements.txt..."
      pip install -r requirements.txt
    fi
  '';
}
