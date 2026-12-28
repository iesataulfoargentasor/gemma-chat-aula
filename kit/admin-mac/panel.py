"""Adaptador privado para la aplicación local. JSON por tuberías, sin servidor."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gestionar as g


def visible(row):
    return dict(id=row['id'], alias=row['alias'], active=row['digest'] is not None,
                updated=row.get('updated', ''))


def run(request):
    g.check(os.getuid() != 0, 'Abre la aplicación desde tu sesión habitual del Mac.')
    g.private(g.ROOT, True)
    g.check(b'function accountHistory(user)' in (g.ROOT/'gemma.mjs').read_bytes(),
            'Ejecuta aula.py configurar antes de abrir el panel.')
    users = g.read()
    op = request['op']
    if op == 'list':
        return dict(users=[visible(row) for row in users])
    if op == 'create':
        return dict(token=g.update('create', request['alias']))
    g.check(op in ('rename', 'rotate', 'revoke'), 'Acción desconocida.')
    previous = request['user']
    row = next((r for r in users if visible(r) == previous), None)
    g.check(row is not None, 'El registro ha cambiado. Actualiza la lista y vuelve a intentarlo.')
    return dict(token=g.update(op, row['alias'], row, request.get('alias')))


if __name__ == '__main__':
    try:
        result = run(json.load(sys.stdin))
    except (FileNotFoundError, PermissionError):
        result = dict(error='No se puede acceder a la instalación local de Gemma. Revisa los permisos y la activación de usuarios.')
    except ValueError as exc:
        result = dict(error=str(exc) if type(exc) is ValueError else 'Revisa el formato del registro de usuarios.')
    except Exception:
        result = dict(error='No se ha podido completar la operación. Actualiza la lista antes de continuar.')
    sys.stdout.buffer.write(json.dumps(result).encode('ascii'))
