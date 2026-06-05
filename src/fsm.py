# src/fsm.py

from enum import Enum
import time



# MODES
class Mode(Enum):
    NAVIGATION = 0
    OBJECT_DETECTION = 1
    LOW_CONFIDENCE = 2



# SYSTEM STATES
class SystemState(Enum):
    INIT = 0
    CALIBRATION = 1
    RUNNING = 2
    ERROR = 3



# NAVIGATION FSM
class NavigationFSM:

    def __init__(self):

        self.system_state = SystemState.INIT
        self.mode = Mode.NAVIGATION

        self.last_transition = time.time()

        self.current_fsm_state = "INIT"

    
    # MODE SWITCHING
    
    def set_mode(self, new_mode):

        if self.mode != new_mode:
            self.mode = new_mode
            self.last_transition = time.time()

    
    # SYSTEM UPDATE
    
    def update(self, fused_state):

        
        # INIT → CALIBRATION
        
        if self.system_state == SystemState.INIT:
            self.system_state = SystemState.CALIBRATION
            self.current_fsm_state = "CALIBRATING"
            return self.system_state, self.mode, self.current_fsm_state

        
        # CALIBRATION → RUNNING
        
        elif self.system_state == SystemState.CALIBRATION:

            if fused_state.get("calibrated", False):
                self.system_state = SystemState.RUNNING
                self.current_fsm_state = "READY"

            return self.system_state, self.mode, self.current_fsm_state

        
        # RUNNING
        
        elif self.system_state == SystemState.RUNNING:

            mode = fused_state.get("mode", "NAVIGATION")

            #  FAILSAFE 
            if mode == "FAILSAFE":
                self.set_mode(Mode.LOW_CONFIDENCE)
                self.current_fsm_state = "LOW_CONFIDENCE"
                return self.system_state, self.mode, self.current_fsm_state

            # OBJECT DETECTION 
            elif mode == "OBJECT":
                self.set_mode(Mode.OBJECT_DETECTION)
                self.current_fsm_state = "OBJECT_QUERY"
                return self.system_state, self.mode, self.current_fsm_state

            #  NAVIGATION
            else:
                self.set_mode(Mode.NAVIGATION)

                fsm_state = fused_state.get("fsm_state", "UNKNOWN")

                if fsm_state == "STOP":
                    self.current_fsm_state = "STOP"

                elif fsm_state == "REORIENT":
                    self.current_fsm_state = "REORIENT"

                elif fsm_state == "NAVIGATE_FORWARD":
                    self.current_fsm_state = "FORWARD"

                elif fsm_state == "AVOID_LEFT":
                    self.current_fsm_state = "TURN_LEFT"

                elif fsm_state == "AVOID_RIGHT":
                    self.current_fsm_state = "TURN_RIGHT"

                else:
                    self.current_fsm_state = "UNKNOWN"

                return self.system_state, self.mode, self.current_fsm_state

        
        # ERROR
        else:
            self.system_state = SystemState.ERROR
            self.current_fsm_state = "ERROR"

            return self.system_state, self.mode, self.current_fsm_state