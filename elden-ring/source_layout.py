"""Accept only the two known representations of PPSA04609 01.018.001."""
import hashlib
def read_game(src):
    game=(src/'eboot.bin').read_bytes()
    param=(src/'sce_sys/param.json').read_bytes()
    key=hashlib.sha256(game).hexdigest(),hashlib.sha256(param).hexdigest()
    layouts={
        ('92ada9a7c8657151feb2bdd24f7660016a5bfe29079ac3964e7a29e154d33d69',
         '0bead76dfbf93d9819654e29975284031543d63fff92f604208a5a70692642b6'):(0x19c90,24400),
        ('5b9631acc54c1201650ba129a73d62c2683a26215ae43dbddea62103a7c5c423',
         '842989cb425c142bef5c410f9e9120d04dd92b530416546bcc29399dc63107ec'):(0x4000,0)}
    if key not in layouts:
        raise ValueError('Unknown executable or metadata')
    start,delta=layouts[key]
    return game[start:],param,delta
