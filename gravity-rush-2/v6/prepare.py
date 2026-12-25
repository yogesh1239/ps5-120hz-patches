from pathlib import Path
import re
parts='camera_reach mob_float gravity_kick gravity_slide float_spin crow_circle slide_camera camera_follow speed_streaks kat_steps kick_landing frame_windows layout_clock path_steps cord_bend turn_blends'.split()
def prepare(repo,tmp):
    source=repo/'src/graphics/gr2port'
    def read(name):
        return re.sub(r'^#(?:include|pragma).*$', '',(source/name).read_text(),flags=re.M)
    content=read('game_clock.h')
    calls=''
    for part in parts:
        s=read(part+'.cpp')
        if part=='turn_blends':
            s=s[:s.index('VAddr g_module_base')]+Path(__file__).with_name('blend.inc').read_text()
        name=re.search(r'namespace Gr2Port::(\w+) ',s)[1]
        s=s.replace('Settings::Get().game.frame_rate','120')
        s=s.replace('c.mov(rcx, module_base + FrameTimes - Hooks::CodeBase);',
                    'c.lea(rcx, ptr[rip + Hooks::Code(module_base, FrameTimes)]);')
        for fn,expr in [('StepShare','share(c,module_base)'),('FrameFraction','power(c,module_base,true)'),
                        ('Kept','power(c,module_base,false)')]:
            s=re.sub(r'c.mov\(rax, reinterpret_cast<u64>\(&'+fn+r'\)\);\s*c.call\(rax\);','Hooks::'+expr+';',s)
        s=re.sub(r'c.mov\(rax, reinterpret_cast<u64>\(kind == Kind::Kept \? &Kept : &Taken\)\);\s*c.call\(rax\);','Hooks::power(c,module_base,kind != Kind::Kept);',s)
        assert 'reinterpret_cast' not in s and 'module_base +' not in s and 'c.call(rax)' not in s,part
        content+='\n'+s
        calls+=f'std::cout<<"# {part}\\n"; {name}::Install(base,c,0x10000);\n'
    (tmp/'upstream.inc').write_text(content)
    (tmp/'install.inc').write_text(calls)
