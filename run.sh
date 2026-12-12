#!/usr/bin/env bash
# Abre o Godot Pet (usa o Python do sistema, que já tem GTK3 e cairo).
# Se você já está no grupo `input` mas ainda não saiu/entrou na sessão,
# roda com `sg input` para ler teclado/mouse globais mesmo assim.
cd "$(dirname "$0")"
CMD=(/usr/bin/python3 godot_pet.py "$@")
if ! id -nG | grep -qw input && getent group input | cut -d: -f4 | tr ',' '\n' | grep -qx "$USER"; then
  exec sg input -c "$(printf '%q ' "${CMD[@]}")"
fi
exec "${CMD[@]}"
