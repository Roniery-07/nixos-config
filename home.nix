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
    wofi
    tree-sitter
  ];

  programs.nix-your-shell = {
    enable = true;
    enableZshIntegration = true;
  };

  programs.zsh = {
    enable = true;
    oh-my-zsh = {
      enable = true;
      plugins = ["git"];
      theme = "robbyrussell";
    };
  };

  xdg.configFile = {
    "hypr".source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDir}/hypr";
    "waybar".source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDir}/waybar";
    "nvim".source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDir}/nvim";
    "kitty".source = config.lib.file.mkOutOfStoreSymlink "${dotfilesDir}/kitty";
  };



  programs.home-manager.enable = true;
}
