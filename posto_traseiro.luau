-- Rear panel for the local Bandeirante support truck.
-- Runs only on the game simulating the chassis.
local keys = "bandeirante_posto_teclas"
local line = "bandeirante_posto_apoio"
local equipment = {
    { id = "truck", label = "Pickup" },
    { id = "dozer", label = "Trator de esteiras" },
    { id = "excavator", label = "Escavadeira" },
    { id = "loader", label = "Carregadeira" },
    { id = "hauler", label = "Caminhão articulado" },
}

local chassis = machine.body("chassis")
local selection = 0
local cooldown = 0

local function atRear()
    if not chassis or machine.occupied() or math.abs(machine.speed()) > 0.2 then
        return false
    end

    local controlled = loader.controlled()
    if not controlled or not string.find(controlled, "walker", 1, true) then
        return false
    end

    local player = loader.player_pos()
    if not player then
        return false
    end

    local p = chassis:position()
    local nose = chassis:forward()
    local length = math.sqrt(nose.x * nose.x + nose.z * nose.z)
    if length < 0.5 then
        return false
    end

    local fx, fz = nose.x / length, nose.z / length
    local dx, dz = player.x - p.x, player.z - p.z
    local back = -(dx * fx + dz * fz)
    local side = dx * fz - dz * fx
    return back >= 3.25 and back <= 5.75 and math.abs(side) <= 1.25
        and math.abs(player.y - p.y) <= 1.8
end

function step(dt)
    if not loader or not loader.spawn or not loader.key_pressed or not loader.controlled then
        return
    end

    cooldown = math.max(0, cooldown - dt)
    if not atRear() then
        selection = 0
        return
    end

    if loader.key_pressed(keys, "selection") then
        selection = selection % #equipment + 1
    end
    if selection == 0 then
        loader.show(line, "Posto de apoio: F7 abre a seleção de veículos", 0.35)
        return
    end

    local item = equipment[selection]
    loader.show(line, "Posto de apoio: " .. item.label .. " | F7 próximo | F9 chamar", 0.35)
    if loader.key_pressed(keys, "deliver") and cooldown == 0 then
        cooldown = 3
        if loader.spawn(item.id) then
            loader.toast("Pedido enviado: " .. item.label)
            selection = 0
        else
            loader.toast("Não foi possível enviar o pedido. Tente novamente.")
        end
    end
end
