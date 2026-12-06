{ pkgs, ... }:
{
    services.udev.packages = with pkgs; [
	plataform-core.udev
	opencd
    ];
}
