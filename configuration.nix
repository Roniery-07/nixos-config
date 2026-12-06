{ config, lib, pkgs, ... }:

{
  imports = [
    ./modules/nixos/hardware.nix
    ./modules/nixos/boot.nix
    ./modules/nixos/desktop.nix
    ./modules/nixos/system-packages.nix
  ];

  networking.hostName = "nixosbtw";
  networking.networkmanager.enable = true;

  time.timeZone = "America/Sao_Paulo";

  i18n.defaultLocale = "en_US.UTF-8";
  console = {
    keyMap = "us";
  };

  users.users.roniery-abreu = {
    isNormalUser = true;
    shell = pkgs.zsh;
    extraGroups = [ "wheel" "networkmanager" "video" "audio" "dialout"];
    description = "Roniery Abreu";
  };

  programs.nix-ld.enable = true;

  services.openssh.enable = true;

  system.stateVersion = "26.05";
}
