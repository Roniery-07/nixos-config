{ config, pkgs, ... }:

{
  programs.firefox = {
    enable = true;
    policies = {
      DisableTelemetry = true;
      DisableFirefoxStudies = true;
      DisablePocket = true;
      EnableTrackingProtection = {
        Value = true;
        Locked = true;
      };
    };
  };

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
