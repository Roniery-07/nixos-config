{ config, pkgs, ... }:
let
  pythonEnv = pkgs.python3.withPackages (ps: [ ps.pygobject3 ]);

  waybarAudioPopup = pkgs.stdenv.mkDerivation {
    pname = "waybar-audio-popup";
    version = "0.1.0";
    dontUnpack = true;

    nativeBuildInputs = [
      pkgs.wrapGAppsHook3
      pkgs.gobject-introspection
    ];

    buildInputs = [
      pkgs.gtk3
      pkgs.gtk-layer-shell
    ];

    installPhase = ''
      mkdir -p $out/bin
      printf '%s\n' \
        '#!${pkgs.bash}/bin/bash' \
        'LD_PRELOAD="${pkgs.gtk-layer-shell}/lib/libgtk-layer-shell.so" exec ${pythonEnv}/bin/python3 "$HOME/.config/waybar/scripts/audio-popup.py" "$@"' \
        > $out/bin/waybar-audio-popup
      chmod +x $out/bin/waybar-audio-popup
    '';

    preFixup = ''
      gappsWrapperArgs+=(
        --prefix PATH : "${pkgs.lib.makeBinPath [ pkgs.pulseaudio pkgs.wireplumber ]}"
      )
    '';
  };
in
{
  home.packages = [ waybarAudioPopup ];

  home.pointerCursor = {
    gtk.enable = true;
    x11.enable = true;
    package = pkgs.bibata-cursors;
    name = "Bibata-Modern-Ice";
    size = 24;
  };

  services.playerctld.enable = true;
}

