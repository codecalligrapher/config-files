---
title: "Setting up my Terminal"
date: 2025-09-24T00:00:00-00:00
draft: false 
tags: []
showReadingTime: true 
draft: false 
---

1. Install
`sudo dnf install hyprland`
2. Create a Desktop Entry
Add the following:
```
[Desktop Entry]
Version=1.0
Type=Application
Name=Awesome
Comment=The awesome window manager
TryExec=awesome
Exec=awesome
NoDisplay=false
Categories=WindowManager;
```
to `/usr/share/wayland-sessions/awesome.desktop` 

![Login Options](./images/configuring-awesome/loginoptions.png)