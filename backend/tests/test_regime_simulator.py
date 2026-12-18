import numpy as np
from backend.engine.simulator import simulate_regime_switching


def test_regime_switching_paths_and_occupancy():
 r=simulate_regime_switching([100.],[[.05],[.1]],[[[.04]],[[.09]]],[[.9,.1],[.2,.8]],[1.,0.],100,20,seed=4)
 assert r["paths"].shape==(100,21,1); assert np.all(r["paths"]>0); assert np.isclose(r["occupancy"].sum(),1)
