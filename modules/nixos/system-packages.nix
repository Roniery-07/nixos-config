{ config, pkgs, ... }:

{
  programs.firefox.enable = true;
  programs.git.enable = true;
  programs.zsh.enable = true;

  environment.systemPackages = with pkgs; [
    vim
    wget
    waybar
    neovim
    wl-clipboard
    brightnessctl
    pavucontrol
    wofi
    kitty
    hyprpaper
  ];
}
