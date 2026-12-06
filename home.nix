{ config, lib, pkgs, ... }:

{
  imports = [
    ./modules/home/packages.nix
    ./modules/home/dotfiles.nix
    ./modules/home/zsh.nix
  ];

  config = {  
      home.username = "roniery-abreu";
      home.homeDirectory = "/home/roniery-abreu";
      home.stateVersion = "26.05";

      programs.nix-your-shell = {
	enable = true;
	enableZshIntegration = true;
      };

      programs.home-manager.enable = true;
   };


  options.home.dotfilesDir = lib.mkOption {
    type = lib.types.str;
    default = "${config.home.homeDirectory}/nixos-config/dotfiles";
    description = "Absolute path to dotfiles";
  };

}
