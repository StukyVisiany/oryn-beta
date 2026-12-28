# Simpan di ~/.config/fish/conf.d/oryn-watch.fish
status is-interactive; or exit

set -g __oryn_cmds pacman yay paru makepkg make cmake ninja cargo pip npm

for c in $__oryn_cmds
    function $c --wraps $c --inherit-variable c
        if command -q oryn-watch
            command oryn-watch $c $argv
        else
            command $c $argv
        end
    end
end

function sudo --wraps sudo
    if contains -- "$argv[1]" $__oryn_cmds; and command -q oryn-watch
        command oryn-watch sudo $argv
    else
        command sudo $argv
    end
end
