# Pacotes pessoais instalados apenas para o seu usuário
{ config, pkgs, inputs, ... }:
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
    tmux
    inputs.llm-agents.packages.${pkgs.stdenv.hostPlatform.system}.antigravity-cli
    clang-tools
    nixd
  ];
}
