{ config, pkgs, ... }:

{
  xdg.configFile = {
    "hypr".source = config.lib.file.mkOutOfStoreSymlink "${config.home.dotfilesDir}/hypr";
    "waybar".source = config.lib.file.mkOutOfStoreSymlink "${config.home.dotfilesDir}/waybar";
    "nvim".source = config.lib.file.mkOutOfStoreSymlink "${config.home.dotfilesDir}/nvim";
    "kitty".source = config.lib.file.mkOutOfStoreSymlink "${config.home.dotfilesDir}/kitty";
    "wofi".source = config.lib.file.mkOutOfStoreSymlink "${config.home.dotfilesDir}/wofi";
  };
}
