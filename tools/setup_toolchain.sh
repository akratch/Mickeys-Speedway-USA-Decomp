#!/usr/bin/env bash
# Accept a preinstalled toolchain or copy a complete pair from a local DKR
# checkout. The build and ROM verification check the actual compiler output.
set -eu

cd "$(dirname "$0")"
DKR="${DKR_PATH:-$(cd .. && pwd)/../Diddy-Kong-Racing}"

# Check the executables needed by the Makefile. IDO also needs its companion
# programs and libraries from the same compiler distribution.
toolchain_present() {
  local ido_dir=$1 binutils_dir=$2 tool
  [ -f "$ido_dir/cc" ] && [ -x "$ido_dir/cc" ] || return 1
  for tool in as ld objcopy objdump strip; do
    [ -f "$binutils_dir/mips64-elf-$tool" ] && [ -x "$binutils_dir/mips64-elf-$tool" ] || return 1
  done
}

if toolchain_present ido binutils; then
  echo "Using existing IDO and MIPS binutils in tools/"
  exit 0
fi

IDO_SUBDIR="macos"
case "$(uname -s)" in
  Darwin)
    ;;
  Linux)
    IDO_SUBDIR="linux"
    ;;
  *)
    echo "Unsupported OS: $(uname -s)." >&2
    echo "This script only supports macOS, and Linux when a DKR checkout with" >&2
    echo "Linux IDO output is available via DKR_PATH." >&2
    exit 1
    ;;
esac

if toolchain_present "$DKR/tools/ido-recomp/$IDO_SUBDIR" "$DKR/tools/binutils"; then
  rsync -a "$DKR/tools/binutils/" binutils/
  rsync -a "$DKR/tools/ido-recomp/$IDO_SUBDIR/" ido/
  echo "Toolchain copied from $DKR"
else
  cat >&2 <<'EOF'
No complete IDO and MIPS binutils pair was found. Set DKR_PATH to a
local checkout with both tools, or install them before running gmake setup.

binutils (mips64-elf-{as,ld,objcopy,objdump,strip}):
  Obtain GNU binutils for target mips64-elf from
  https://www.gnu.org/software/binutils/ or a trusted build for your host.
  Symlink or copy the prefixed executables into tools/binutils/.

IDO 5.3:
  Obtain the full recompiled toolchain for your host from
  https://github.com/decompals/ido-static-recomp and install it under tools/ido/.
  Keep cc with its companion programs and libraries.
EOF
  exit 1
fi
