"""Processing chain manipulation utilities."""

def add_effect_to_chain(vmo, effect_dict):
    chain = vmo.get("chain", [])
    effect_dict["order"] = len(chain) + 1
    chain.append(effect_dict)
    vmo["chain"] = chain
    return vmo

def remove_effect_from_chain(vmo, order):
    chain = vmo.get("chain", [])
    new_chain = [e for e in chain if e.get("order") != order]
    for i, e in enumerate(new_chain, 1):
        e["order"] = i
    vmo["chain"] = new_chain
    return vmo

def list_chain(vmo):
    return vmo.get("chain", [])

def clear_chain(vmo):
    vmo["chain"] = []
    return vmo