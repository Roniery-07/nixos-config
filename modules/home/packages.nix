# Pacotes pessoais instalados apenas para o seu usuário
{ config, pkgs, ... }:
{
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
}
