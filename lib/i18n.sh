
t() {
  local key="$1" lang="${LANGUAGE:-en}"
  if [ "$lang" = "nl" ]; then
    case "$key" in
      wizard_language_header) printf 'Taal / Language' ;;
      wizard_position_header) printf 'Waar moet de HUD staan?' ;;
      wizard_metrics_header) printf 'Welke statistieken moet de HUD tonen?' ;;
      wizard_metrics_menu)
        printf '%s\n' \
          '    1) NVIDIA App-stijl (aanbevolen): FPS, 1% low, GPU-gebruik/temp/klok/vermogen/fan,' \
          '       VRAM, CPU-gebruik/temp/klok, RAM' \
          '    2) Minimaal: FPS, GPU-gebruik, GPU-temp, CPU-gebruik' \
          '    3) Volledig: alles inclusief frametime (ms) en frametime-grafiek' \
          '    4) Alleen FPS: compacte teller in-game' \
          '    5) Aangepast: kies elke statistiek zelf' ;;
      wizard_custom_header) printf 'Kies per statistiek (j/n)' ;;
      wizard_no_metrics) printf 'Geen statistieken gekozen; NVIDIA App-voorinstelling wordt gebruikt.' ;;
      done_title) printf 'Klaar!' ;;
      label_gpu) printf 'GPU:' ;;
      label_position) printf 'HUD-positie:' ;;
      label_style) printf 'Stijl:' ;;
      label_desktop_overlay) printf 'Desktop-overlay:' ;;
      label_stats) printf 'Statistieken:' ;;
      label_mangohud) printf 'MangoHud-config:' ;;
      label_settings) printf 'Gebruikersinstellingen:' ;;
      label_shortcuts) printf 'Sneltoetsen:' ;;
      label_desktop_on) printf 'aan (alle apps / hele bureaublad, altijd bovenop)' ;;
      label_desktop_off) printf 'uit' ;;
      label_test) printf 'Test:' ;;
      label_customize) printf 'Aanpassen:' ;;
      label_customize_menu) printf 'app-menu -> "NVIDIA-overlay instellingen"' ;;
      label_customize_alt) printf '(of: %%s --reconfigure, of bewerk settings.conf + %%s --apply)' ;;
      label_uninstall) printf 'Verwijderen:' ;;
      label_note_logout) printf 'Let op: log één keer uit en weer in zodat MANGOHUD=1 voor alle apps actief is' ;;
      label_note_logout2) printf 'in je sessie. In deze sessie geldt het al voor nieuw gestarte apps.' ;;
      label_shortcut_info) printf 'De sneltoets werkt in elke app (KDE: KGlobalAccel, GNOME: Aangepaste sneltoets).' ;;
      label_separators) printf 'Scheidingstekens (|):' ;;
      uninstall_confirm) printf 'De nvidia-overlay-integratie verwijderen?' ;;
      cancelled) printf 'Geannuleerd.' ;;
      uninstall_header) printf 'nvidia-overlay verwijderen' ;;
      uninstall_removed) printf 'Verwijderd.' ;;
      uninstall_packages_kept) printf 'Pakketten in je nix-profiel (mangohud, socat, ...) zijn niet verwijderd.' ;;
      uninstall_packages_hint) printf 'Verwijder ze desgewenst met: nix profile remove mangohud socat vulkan-tools' ;;
      uninstall_logout) printf 'Log uit en weer in om de wijzigingen overal toe te passen.' ;;
      doctor_header) printf 'nvidia-overlay diagnose' ;;
      doctor_summary) printf 'Diagnose: %%s ok, %%s waarschuwingen, %%s fouten' ;;
      doctor_issues_found) printf 'Er zijn problemen gevonden. Voer ./install.sh --apply uit om veelvoorkomende problemen op te lossen.' ;;
      doctor_healthy) printf 'Alles ziet er goed uit.' ;;
      steam_header) printf 'Steam: mangohud %%command%% instellen' ;;
      steam_detected) printf 'Gevonden Steam-games:' ;;
      steam_no_games) printf 'Geen Steam-games gevonden in de standaardmappen.' ;;
      steam_step1) printf '1) Open Steam en ga naar Bibliotheek.' ;;
      steam_step2) printf '2) Klik met de rechtermuisknop op een game en kies Eigenschappen.' ;;
      steam_step3) printf '3) Ga naar het tabblad Algemeen en open Startopties.' ;;
      steam_step4) printf '4) Vul in: mangohud %%command%%' ;;
      steam_step5) printf '5) Sluit het venster; de overlay verschijnt bij de volgende start van de game.' ;;
      steam_note) printf 'Tip: Vul alleen mangohud %%command%% in, niet de volledige map van de game.' ;;
      steam_auto_apply) printf 'Automatisch: nvidia-overlay --steam-apply (ongedaan maken: nvidia-overlay --steam-revert)' ;;
      *) printf '%s' "$key" ;;
    esac
  else
    case "$key" in
      wizard_language_header) printf 'Language / Taal' ;;
      wizard_position_header) printf 'Where should the HUD be placed?' ;;
      wizard_metrics_header) printf 'Which statistics should the HUD show?' ;;
      wizard_metrics_menu)
        printf '%s\n' \
          '    1) NVIDIA App style (recommended): FPS, 1% low, GPU usage/temp/clock/power/fan,' \
          '       VRAM, CPU usage/temp/clock, RAM' \
          '    2) Minimal: FPS, GPU usage, GPU temp, CPU usage' \
          '    3) Full: everything including frametime (ms) and frametime graph' \
          '    4) FPS only: compact in-game counter' \
          '    5) Custom: choose each statistic yourself' ;;
      wizard_custom_header) printf 'Choose per statistic (y/n)' ;;
      wizard_no_metrics) printf 'No statistics selected; using the NVIDIA App preset.' ;;
      done_title) printf 'Done!' ;;
      label_gpu) printf 'GPU:' ;;
      label_position) printf 'HUD position:' ;;
      label_style) printf 'Style:' ;;
      label_desktop_overlay) printf 'Desktop overlay:' ;;
      label_stats) printf 'Statistics:' ;;
      label_mangohud) printf 'MangoHud config:' ;;
      label_settings) printf 'User settings:' ;;
      label_shortcuts) printf 'Shortcuts:' ;;
      label_desktop_on) printf 'on (all apps / whole desktop, always on top)' ;;
      label_desktop_off) printf 'off' ;;
      label_test) printf 'Test:' ;;
      label_customize) printf 'Customize:' ;;
      label_customize_menu) printf 'app menu -> "NVIDIA-overlay settings"' ;;
      label_customize_alt) printf '(or: %%s --reconfigure, or edit settings.conf + %%s --apply)' ;;
      label_uninstall) printf 'Uninstall:' ;;
      label_note_logout) printf 'Note: log out and back in once so MANGOHUD=1 is active for all apps' ;;
      label_note_logout2) printf 'in your session. In this session it already applies to newly started apps.' ;;
      label_shortcut_info) printf 'The shortcut works in every app (KDE: KGlobalAccel, GNOME: Custom Shortcut).' ;;
      label_separators) printf 'Separators (|):' ;;
      uninstall_confirm) printf 'Remove the nvidia-overlay integration?' ;;
      cancelled) printf 'Cancelled.' ;;
      uninstall_header) printf 'Removing nvidia-overlay' ;;
      uninstall_removed) printf 'Removed.' ;;
      uninstall_packages_kept) printf 'Packages in your nix profile (mangohud, socat, ...) were not removed.' ;;
      uninstall_packages_hint) printf 'Remove them if desired with: nix profile remove mangohud socat vulkan-tools' ;;
      uninstall_logout) printf 'Log out and back in to apply the changes everywhere.' ;;
      doctor_header) printf 'nvidia-overlay doctor' ;;
      doctor_summary) printf 'Doctor: %%s ok, %%s warnings, %%s errors' ;;
      doctor_issues_found) printf 'Problems were found. Run ./install.sh --apply to fix common issues.' ;;
      doctor_healthy) printf 'Everything looks good.' ;;
      steam_header) printf 'Steam: set mangohud %%command%%' ;;
      steam_detected) printf 'Detected Steam games:' ;;
      steam_no_games) printf 'No Steam games found in the default locations.' ;;
      steam_step1) printf '1) Open Steam and go to Library.' ;;
      steam_step2) printf '2) Right-click a game and choose Properties.' ;;
      steam_step3) printf '3) Open the General tab and set Launch Options.' ;;
      steam_step4) printf '4) Enter: mangohud %%command%%' ;;
      steam_step5) printf '5) Close the window; the overlay appears the next time you launch the game.' ;;
      steam_note) printf 'Tip: Enter only mangohud %%command%%, not the full path to the game.' ;;
      steam_auto_apply) printf 'Automatic: nvidia-overlay --steam-apply (undo: nvidia-overlay --steam-revert)' ;;
      *) printf '%s' "$key" ;;
    esac
  fi
}
