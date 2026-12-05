{ config, pkgs, ... }:

{
  home.username = "roniery-abreu";
  home.homeDirectory = "/home/roniery-abreu";

  # Mantenha a mesma versão inicial da instalação
  home.stateVersion = "26.05";

  # Pacotes pessoais instalados apenas para o seu usuário
  home.packages = with pkgs; [
    ripgrep
    fd
    fzf
    btop
    tree
  ];

  # Configuração do NuShell
  programs.nushell = {
    enable = true;
    settings = {
      show_banner = false;
    };
  };

  programs.kitty = {
    enable = true;
    settings = {
      shell = "${pkgs.nushell}/bin/nu";
    };
  };

  programs.nix-your-shell = {
    enable = true;
    enableNushellIntegration = true;
  };


  # Exemplo de gerenciamento de dotfiles (descomente quando copiar suas pastas para /etc/nixos/dotfiles/)
  # xdg.configFile."hypr".source = ./dotfiles/hypr;
  # xdg.configFile."waybar".source = ./dotfiles/waybar;
  # xdg.configFile."nvim".source = ./dotfiles/nvim;

  programs.home-manager.enable = true;
}
