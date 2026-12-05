{ config, pkgs, ... }:

let
  dotfilesDir = "${config.home.homeDirectory}/nixos-config/dotfiles";
in
{
  home.username = "roniery-abreu";
  home.homeDirectory = "/home/roniery-abreu";
  home.stateVersion = "26.05";

  # Pacotes pessoais instalados apenas para o seu usuário
  home.packages = with pkgs; [
    ripgrep
    fd
    fzf
    btop
    tree
    gcc
    gnumake
    unzip
    nodejs
    wl-clipboard
  ];

  # Configuração do NuShell
  programs.nushell = {
    enable = true;
    settings = {
      show_banner = false;
    };
  };


  programs.nix-your-shell = {
    enable = true;
    enableNushellIntegration = true;
  };


  xdg.configFile = {
    "hypr".source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDir}/hypr";
    "waybar".source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDir}/waybar";
    "nvim".source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDir}/nvim";
    "kitty".source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDir}/kitty";
  };

  programs.home-manager.enable = true;
}
