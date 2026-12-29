from mods_base import ENGINE, get_pc #type: ignore
from unrealsdk.unreal import UObject #type: ignore
from .Comms import NotifyEffect, effect_instances
import time
import unrealsdk


class Effect:
    registry = {}
    running_effects = []
    effect_name:str
    display_name:str = "Missing Display Name"

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        Effect.registry[cls.effect_name] = cls()#type:ignore
    
    def __init__(self) -> None:
        self.id: int = -1
        self.effect_name:str
        self.duration:float = 0.0
        self.args:list = []
        self.is_running:bool = False
        self.pc:UObject
        self.start_time: float = time.time()
        self.viewer:str
        self.viewers = None
        self.sourcedetails = None
        self.from_client: bool = False
        self.quantity = None
        self.unique_identifier = None
        
    Sounds = {
        "None": "None",
        "Ding": "Ake_UI.UI_HUD.Ak_Play_UI_Alert_CoOp_Ding",
        "Token": "Ake_UI.UI_HUD.Ak_Play_UI_HUD_Token_Unlocked",
        "Mission": "Ake_UI.UI_Mission.Ak_Play_UI_Accept_Mission_03",
    }

    def run_effect(self, response:str = "Success", respond:bool = True):
        #print(f"running effect {self.effect_name} with id {self.id}. the current args are {self.args} and its duration is {self.duration}")
        hud = self.pc.GetHUDMovie()
        if hud != None:
            hud.ClearTrainingText()
            hud.AddTrainingText(f"{self.display_name}", "Crowd Control", 3.5 * ENGINE.GetCurrentWorldInfo().TimeDilation, unrealsdk.make_struct("Color"), "", False, 0, self.pc.PlayerReplicationInfo, True, 0)
        from . import EffectSound
        if EffectSound.value != "None":
            self.pc.PlayUIAkEvent(unrealsdk.find_object("AkEvent", self.Sounds[EffectSound.value]))
        if not get_pc().PlayerReplicationInfo.bIsPartyLeader:
            respond = False
        if self.duration:
            Effect.running_effects.append(self.effect_name)
            self.is_running = True
            if response == "Finished":
                response = "Success"
            if respond:
                NotifyEffect(self.id, response, self.effect_name, self.pc, self.duration * 1000)
        else:
            global effect_instances
            effect_instances.discard(self)
            if respond:
                NotifyEffect(self.id, response, self.effect_name, self.pc)

    def fix_player_controller(self):
        # self.pc is a raw pointer saved when the effect started. after a map load the old controller gets destroyed and
        # touching any property on it reads freed memory and crashes the game, so only ever compare its address here
        gri = ENGINE.GetCurrentWorldInfo().GRI
        players = [playerState for playerState in gri.PRIArray if playerState is not None and playerState.Owner is not None] if gri is not None else []
        pc_address = self.pc._get_address() if self.pc is not None else 0
        for playerState in players:
            if pc_address == playerState.Owner._get_address():
                return                                                              # still the same live controller, nothing to fix
        for playerState in players:                                                 # we have a problem the saved player controller object in this effect doesnt exist anymore, employ backup strat
            if self.unique_identifier == playerState.PlayerName:                    # this is the best unique identifier i could find in the playerstate that i know is always there, i know its not ideal
                self.pc = playerState.Owner
                return
        self.pc = get_pc()                                                          # we have a real problem, panic and just put it on the host now i guess

    def stop_effect(self, response: str = "Finished", respond:bool = True): #available responses: https://developer.crowdcontrol.live/sdk/simpletcp/structure.html#effect-instance-messages
        self.is_running = False
        Effect.running_effects.remove(self.effect_name)
        if not get_pc().PlayerReplicationInfo.bIsPartyLeader:
            respond = False
        self.fix_player_controller()
        if respond:
            NotifyEffect(self.id, response, self.effect_name, self.pc)
        if self.duration:
            hud = self.pc.GetHUDMovie()
            if hud != None:
                hud.ClearTrainingText()
                hud.AddTrainingText(f"{self.display_name}", "Crowd Control", 3.5 * ENGINE.GetCurrentWorldInfo().TimeDilation, unrealsdk.make_struct("Color"), "", False, 0, self.pc.PlayerReplicationInfo, True, 0)


    def on_map_change(self):
        #runs as soon as the loading screen finishes
        pass

    def map_change_finalized(self):
        #runs once the player can see
        pass