"""Panel gráfico local. El registro solo guarda huellas de los tokens."""
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from motor import gestionar as g

def start():
    win=tk.Tk()
    win.title('Gemma Aula · Accesos locales')
    win.geometry('740x460')
    win.minsize(630,370)
    wrap=ttk.Frame(win,padding=20)
    wrap.pack(fill='both',expand=True)
    ttk.Label(wrap,text='Personas invitadas',font=('Arial',20,'bold')).pack(anchor='w')
    ttk.Label(wrap,text='Tu cuenta personal se gestiona aparte. Cada alias pertenece siempre a la misma persona.').pack(anchor='w',pady=8)
    search=tk.StringVar()
    box=ttk.Frame(wrap);box.pack(fill='x')
    ttk.Label(box,text='Buscar').pack(side='left')
    ttk.Entry(box,textvariable=search).pack(side='left',fill='x',expand=True,padx=10)
    table=ttk.Treeview(wrap,columns=('name','state','date'),show='headings',selectmode='browse')
    for col,name,w in [('name','Alias',260),('state','Acceso',105),('date','Último cambio',170)]:
        table.heading(col,text=name)
        table.column(col,width=w)
    table.pack(fill='both',expand=True,pady=14)
    rows={}
    def refresh(*args):
        table.delete(*table.get_children())
        rows.clear()
        for row in g.read():
            if search.get().strip().casefold() not in row['alias'].casefold():continue
            key=row['id'];rows[key]=row
            table.insert('','end',iid=key,values=(row['alias'],'Activo' if row['digest'] else 'Revocado',row['updated'][:16].replace('T',' ')))
    def show(secret,name):
        dialog=tk.Toplevel(win)
        dialog.title('Token de '+name)
        dialog.transient(win)
        dialog.grab_set()
        ttk.Label(dialog,text='Copia el token ahora y entrégalo en privado a '+name+'.').pack(padx=18,pady=12)
        entry=ttk.Entry(dialog,width=70,show='•')
        entry.insert(0,secret)
        entry.configure(state='readonly')
        entry.pack(padx=18,pady=6)
        def copy():
            win.clipboard_clear()
            win.clipboard_append(secret)
            copybtn.configure(text='Copiado')
        copybtn=ttk.Button(dialog,text='Copiar token',command=copy);copybtn.pack(pady=5)
        ttk.Label(dialog,text='Tras pegarlo, copia otro texto para sustituirlo. Si lo pierdes, renuévalo.').pack(padx=18)
        ttk.Button(dialog,text='Cerrar',command=dialog.destroy).pack(pady=12)
    def change(action):
        try:
            old=None
            if action=='create':
                name=simpledialog.askstring('Alta','Alias nuevo',parent=win)
                if not name:return
                name=g.alias(name)
            else:
                if not table.selection():return messagebox.showinfo('Selección','Selecciona una persona en la lista.')
                old=rows[table.selection()[0]]
                name=old['alias']
            new=None
            if action=='rename':
                new=simpledialog.askstring('Editar','Nuevo alias para '+name,initialvalue=name,parent=win)
                if not new:return
            if action in ('revoke','rotate'):
                msg='Revocar el acceso' if action=='revoke' else 'Generar un token nuevo'
                if not messagebox.askyesno('Confirmar',msg+' para '+name+'? El anterior dejará de funcionar. Se conserva el historial.'):return
            key=g.update(action,name,old,new)
            search.set('');refresh()
            if key:show(key,name)
        except (ValueError,OSError) as exc:messagebox.showerror('No se pudo completar',str(exc))
    for op,label in [('create','Crear'),('rename','Editar alias'),('rotate','Renovar / reactivar'),('revoke','Revocar')]:
        ttk.Button(wrap,text=label,command=lambda a=op:change(a)).pack(side='left',padx=3)
    ttk.Button(box,text='Actualizar',command=refresh).pack(side='right')
    search.trace_add('write',refresh)
    refresh();win.mainloop()
