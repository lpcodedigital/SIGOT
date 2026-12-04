import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import CircularProgress from "@mui/material/CircularProgress";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useList, useOne } from "@refinedev/core";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { RevealField } from "../../components/RevealField";
import {
  actualizarContacto,
  archivarMedio,
  cambiarPostura,
  crearContacto,
  crearCorreoContacto,
  crearCuenta,
  crearRedSocialContacto,
  crearTelefonoContacto,
  describeApiError,
  desarchivarMedio,
  eliminarCanal,
  eliminarContacto,
  eliminarCuenta,
  MEDIOS_RESOURCE,
  POSTURA_OPTIONS,
  RED_SOCIAL_OPTIONS,
  TELEFONO_TIPO_OPTIONS,
  type Banco,
  type Contacto,
  type CuentaBancaria,
  type HistorialPostura,
  type Medio,
  type Postura,
  type TelefonoTipo,
} from "../../lib/prensa";

type Banner = { severity: "success" | "error" | "info"; message: string };

const EMPTY_CUENTA = {
  banco: "",
  titular: "",
  rfc: "",
  clabe: "",
  tarjeta: "",
  principal: false,
  activa: true,
};

type CanalRecurso = "telefonos" | "correos" | "redes-sociales";

interface CanalDraft {
  recurso: CanalRecurso;
  numero: string;
  tipoTelefono: TelefonoTipo;
  usuario: string;
  dominio: string;
  dominioOtro: string;
  tipoRed: string;
  url: string;
  principal: boolean;
}

const EMPTY_CANAL: CanalDraft = {
  recurso: "telefonos",
  numero: "",
  tipoTelefono: "celular",
  usuario: "",
  dominio: "gmail",
  dominioOtro: "",
  tipoRed: "facebook",
  url: "",
  principal: false,
};

const EMPTY_CONTACTO = { nombre: "", principal: false };

function posturaLabel(value: Postura): string {
  return POSTURA_OPTIONS.find((option) => option.value === value)?.label ?? value;
}

function formatDate(value: string): string {
  return new Date(value).toLocaleString("es-MX");
}

export function MedioShow() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { result: medio, query } = useOne<Medio>({ resource: MEDIOS_RESOURCE, id });

  const historialList = useList<HistorialPostura>({
    resource: id ? `prensa/medios/${id}/historial-postura` : "prensa/medios/historial-postura",
    pagination: { pageSize: 200 },
    queryOptions: { enabled: Boolean(id) },
  });
  const cuentasList = useList<CuentaBancaria>({
    resource: id ? `prensa/medios/${id}/cuentas` : "prensa/medios/cuentas",
    pagination: { pageSize: 200 },
    queryOptions: { enabled: Boolean(id) },
  });
  const contactosList = useList<Contacto>({
    resource: id ? `prensa/medios/${id}/contactos` : "prensa/medios/contactos",
    pagination: { pageSize: 200 },
    queryOptions: { enabled: Boolean(id) },
  });
  const bancosList = useList<Banco>({
    resource: "catalogos/bancos",
    pagination: { pageSize: 200 },
  });

  const [tab, setTab] = useState<number>(0);
  const [banner, setBanner] = useState<Banner | null>(null);
  const [busy, setBusy] = useState<boolean>(false);
  const [posturaDraft, setPosturaDraft] = useState<Postura | null>(null);
  const [notaDraft, setNotaDraft] = useState<string>("");
  const [cuentaDraft, setCuentaDraft] = useState({ ...EMPTY_CUENTA });
  const [contactoDraft, setContactoDraft] = useState({ ...EMPTY_CONTACTO });
  const [canalDrafts, setCanalDrafts] = useState<Record<string, CanalDraft>>({});

  const historial = historialList.result.data;
  const cuentas = cuentasList.result.data;
  const contactos = contactosList.result.data;
  const bancos = bancosList.result.data;

  const canalDraftFor = (contactoId: string): CanalDraft =>
    canalDrafts[contactoId] ?? EMPTY_CANAL;

  const updateCanalDraft = (contactoId: string, patch: Partial<CanalDraft>) => {
    setCanalDrafts((previous) => ({
      ...previous,
      [contactoId]: { ...(previous[contactoId] ?? EMPTY_CANAL), ...patch },
    }));
  };

  const resetCanalDraft = (contactoId: string) => {
    setCanalDrafts((previous) => ({ ...previous, [contactoId]: { ...EMPTY_CANAL } }));
  };

  const handlePostura = async () => {
    if (!id || !medio) {
      return;
    }
    const nueva = posturaDraft ?? medio.postura;
    setBusy(true);
    try {
      await cambiarPostura(id, nueva, notaDraft);
      setNotaDraft("");
      setPosturaDraft(null);
      setBanner({ severity: "success", message: "Postura actualizada y registrada en historial." });
      await Promise.all([query.refetch(), historialList.query.refetch()]);
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleArchivar = async () => {
    if (!medio) {
      return;
    }
    setBusy(true);
    try {
      if (medio.archivado) {
        await desarchivarMedio(medio.id);
        setBanner({ severity: "success", message: "Medio restaurado." });
      } else {
        await archivarMedio(medio.id);
        setBanner({ severity: "success", message: "Medio archivado." });
      }
      await query.refetch();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleCuenta = async () => {
    if (!id) {
      return;
    }
    if (!cuentaDraft.banco || !cuentaDraft.titular.trim() || !cuentaDraft.clabe.trim()) {
      setBanner({ severity: "error", message: "Banco, titular y CLABE son obligatorios." });
      return;
    }
    setBusy(true);
    try {
      await crearCuenta(id, {
        banco: cuentaDraft.banco,
        titular: cuentaDraft.titular.trim(),
        rfc: cuentaDraft.rfc.trim() || null,
        clabe: cuentaDraft.clabe.trim(),
        tarjeta: cuentaDraft.tarjeta.trim() || null,
        principal: cuentaDraft.principal,
        activa: cuentaDraft.activa,
      });
      setCuentaDraft({ ...EMPTY_CUENTA });
      setBanner({ severity: "success", message: "Cuenta bancaria agregada." });
      await cuentasList.query.refetch();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteCuenta = async (cuentaId: string) => {
    if (!id) {
      return;
    }
    setBusy(true);
    try {
      await eliminarCuenta(id, cuentaId);
      setBanner({ severity: "success", message: "Cuenta bancaria eliminada." });
      await cuentasList.query.refetch();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleCrearContacto = async () => {
    if (!id) {
      return;
    }
    if (!contactoDraft.nombre.trim()) {
      setBanner({ severity: "error", message: "El nombre del contacto es obligatorio." });
      return;
    }
    setBusy(true);
    try {
      await crearContacto(id, {
        nombre: contactoDraft.nombre.trim(),
        principal: contactoDraft.principal,
      });
      setContactoDraft({ ...EMPTY_CONTACTO });
      setBanner({ severity: "success", message: "Contacto agregado." });
      await contactosList.query.refetch();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleEliminarContacto = async (contactoId: string) => {
    if (!id) {
      return;
    }
    setBusy(true);
    try {
      await eliminarContacto(id, contactoId);
      setBanner({ severity: "success", message: "Contacto eliminado." });
      await contactosList.query.refetch();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleHacerPrincipal = async (contacto: Contacto) => {
    if (!id) {
      return;
    }
    setBusy(true);
    try {
      await actualizarContacto(id, contacto.id, { nombre: contacto.nombre, principal: true });
      setBanner({ severity: "success", message: `${contacto.nombre} es el contacto principal.` });
      await contactosList.query.refetch();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleAgregarCanal = async (contactoId: string) => {
    const draft = canalDraftFor(contactoId);
    setBusy(true);
    try {
      if (draft.recurso === "telefonos") {
        if (!draft.numero.trim()) {
          throw new Error("El número de teléfono es obligatorio.");
        }
        await crearTelefonoContacto(contactoId, {
          codigo_pais: "+52",
          numero: draft.numero.trim(),
          tipo: draft.tipoTelefono,
          proveedor: "",
          whatsapp: false,
          principal: draft.principal,
        });
      } else if (draft.recurso === "correos") {
        if (!draft.usuario.trim()) {
          throw new Error("El usuario del correo es obligatorio.");
        }
        if (draft.dominio === "otro" && !draft.dominioOtro.trim()) {
          throw new Error("Indica el dominio del correo.");
        }
        await crearCorreoContacto(contactoId, {
          usuario: draft.usuario.trim(),
          dominio: draft.dominio,
          dominio_otro: draft.dominio === "otro" ? draft.dominioOtro.trim() : null,
          principal: draft.principal,
        });
      } else {
        if (!draft.url.trim()) {
          throw new Error("La URL o usuario de la red social es obligatorio.");
        }
        await crearRedSocialContacto(contactoId, {
          tipo: draft.tipoRed,
          url_o_usuario: draft.url.trim(),
          principal: draft.principal,
        });
      }
      resetCanalDraft(contactoId);
      setBanner({ severity: "success", message: "Canal agregado al contacto." });
      await contactosList.query.refetch();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleEliminarCanal = async (recurso: CanalRecurso, canalId: string) => {
    setBusy(true);
    try {
      await eliminarCanal(recurso, canalId);
      setBanner({ severity: "success", message: "Canal eliminado." });
      await contactosList.query.refetch();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  if (query.isLoading) {
    return (
      <Box sx={{ display: "flex", justifyContent: "center", py: 6 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (!medio) {
    return <Alert severity="error">No se encontró el medio solicitado.</Alert>;
  }

  const posturaSeleccionada: Postura = posturaDraft ?? medio.postura;

  const datos: [string, string][] = [
    ["Folio", medio.folio],
    ["Nombre", medio.nombre],
    ["Tipo", medio.tipo_medio_nombre],
    ["Rubro", medio.rubro_nombre ?? "—"],
    ["Responsable", medio.responsable_email],
    ["Municipio", medio.municipio_nombre],
    ["Localidad", medio.localidad_nombre ?? "—"],
    ["Postura", medio.postura_display],
    ["Estatus", medio.estatus_display],
    ["Monto base", medio.monto_base ?? "—"],
    ["Día de pago", medio.dia_pago != null ? String(medio.dia_pago) : "—"],
    ["Recurrencia", medio.recurrencia],
    ["Mes de inicio", medio.mes_inicio ?? "—"],
    ["Archivado", medio.archivado ? "Sí" : "No"],
    ["Creado", formatDate(medio.created_at)],
    ["Actualizado", formatDate(medio.updated_at)],
  ];

  return (
    <Box sx={{ width: "100%" }}>
      <Stack
        direction={{ xs: "column", md: "row" }}
        justifyContent="space-between"
        alignItems={{ xs: "stretch", md: "center" }}
        spacing={2}
        sx={{ mb: 3 }}
      >
        <Box>
          <Typography variant="h4" component="h1">
            {medio.folio} · {medio.nombre}
          </Typography>
          <Stack direction="row" spacing={1} sx={{ mt: 1 }} alignItems="center" flexWrap="wrap">
            <Chip size="small" label={medio.estatus_display} />
            <Chip size="small" label={medio.postura_display} variant="outlined" />
            {medio.archivado && <Chip size="small" label="Archivado" color="default" />}
          </Stack>
        </Box>
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
          <Button variant="text" onClick={() => navigate("/prensa/medios")}>
            Volver
          </Button>
          <Button
            variant="outlined"
            onClick={() => navigate(`/prensa/medios/edit/${medio.id}`)}
          >
            Editar
          </Button>
          <Button variant="contained" disabled={busy} onClick={handleArchivar}>
            {medio.archivado ? "Restaurar" : "Archivar"}
          </Button>
        </Stack>
      </Stack>

      {banner && (
        <Alert severity={banner.severity} onClose={() => setBanner(null)} sx={{ mb: 2 }}>
          {banner.message}
        </Alert>
      )}

      <Tabs
        value={tab}
        onChange={(_event, value: number) => setTab(value)}
        variant="scrollable"
        allowScrollButtonsMobile
        sx={{ mb: 3 }}
      >
        <Tab label="Datos" />
        <Tab label="Contactos" />
        <Tab label="Cuentas" />
        <Tab label="Historial de postura" />
      </Tabs>

      {tab === 0 && (
        <Paper variant="outlined" sx={{ p: 3 }}>
          <Box
            sx={{
              display: "grid",
              gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" },
              gap: 2,
            }}
          >
            {datos.map(([label, value]) => (
              <Box key={label}>
                <Typography variant="caption" color="text.secondary">
                  {label}
                </Typography>
                <Typography variant="body1">{value}</Typography>
              </Box>
            ))}
          </Box>
        </Paper>
      )}

      {tab === 1 && (
        <Stack spacing={3}>
          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Contactos
            </Typography>
            {contactosList.query.isLoading && <CircularProgress size={24} />}
            {!contactosList.query.isLoading && contactos.length === 0 && (
              <Typography color="text.secondary">Sin contactos registrados.</Typography>
            )}
            <Stack spacing={2} sx={{ mt: 2 }}>
              {contactos.map((contacto) => {
                const draft = canalDraftFor(contacto.id);
                return (
                  <Paper key={contacto.id} variant="outlined" sx={{ p: 2 }}>
                    <Stack
                      direction={{ xs: "column", sm: "row" }}
                      justifyContent="space-between"
                      alignItems={{ xs: "stretch", sm: "center" }}
                      spacing={1}
                    >
                      <Typography variant="subtitle1">
                        {contacto.nombre}
                        {contacto.principal && (
                          <Chip size="small" label="Principal" color="primary" sx={{ ml: 1 }} />
                        )}
                      </Typography>
                      <Stack direction="row" spacing={1} justifyContent="flex-end">
                        {!contacto.principal && (
                          <Button
                            size="small"
                            variant="text"
                            disabled={busy}
                            onClick={() => handleHacerPrincipal(contacto)}
                          >
                            Hacer principal
                          </Button>
                        )}
                        <Button
                          size="small"
                          color="error"
                          variant="text"
                          disabled={busy}
                          onClick={() => handleEliminarContacto(contacto.id)}
                        >
                          Eliminar contacto
                        </Button>
                      </Stack>
                    </Stack>

                    <Stack spacing={0.5} sx={{ mt: 1 }}>
                      {contacto.telefonos.map((telefono) => (
                        <Stack
                          key={telefono.id}
                          direction="row"
                          spacing={1}
                          alignItems="center"
                          justifyContent="space-between"
                        >
                          <Typography variant="body2">
                            Teléfono: {telefono.codigo_pais} {telefono.numero} ({telefono.tipo})
                            {telefono.whatsapp ? " · WhatsApp" : ""}
                          </Typography>
                          <Button
                            size="small"
                            color="error"
                            variant="text"
                            disabled={busy}
                            onClick={() => handleEliminarCanal("telefonos", telefono.id)}
                          >
                            Quitar
                          </Button>
                        </Stack>
                      ))}
                      {contacto.correos.map((correo) => (
                        <Stack
                          key={correo.id}
                          direction="row"
                          spacing={1}
                          alignItems="center"
                          justifyContent="space-between"
                        >
                          <Typography variant="body2">
                            Correo: {correo.usuario}@
                            {correo.dominio === "otro" ? correo.dominio_otro : correo.dominio}
                          </Typography>
                          <Button
                            size="small"
                            color="error"
                            variant="text"
                            disabled={busy}
                            onClick={() => handleEliminarCanal("correos", correo.id)}
                          >
                            Quitar
                          </Button>
                        </Stack>
                      ))}
                      {contacto.redes.map((red) => (
                        <Stack
                          key={red.id}
                          direction="row"
                          spacing={1}
                          alignItems="center"
                          justifyContent="space-between"
                        >
                          <Typography variant="body2">
                            {red.tipo}: {red.url_o_usuario}
                          </Typography>
                          <Button
                            size="small"
                            color="error"
                            variant="text"
                            disabled={busy}
                            onClick={() => handleEliminarCanal("redes-sociales", red.id)}
                          >
                            Quitar
                          </Button>
                        </Stack>
                      ))}
                      {contacto.telefonos.length === 0 &&
                        contacto.correos.length === 0 &&
                        contacto.redes.length === 0 && (
                          <Typography variant="body2" color="text.secondary">
                            Sin canales registrados.
                          </Typography>
                        )}
                    </Stack>

                    <Box
                      sx={{
                        display: "grid",
                        gridTemplateColumns: { xs: "1fr", sm: "repeat(4, 1fr)" },
                        gap: 1,
                        mt: 2,
                        alignItems: "center",
                      }}
                    >
                      <TextField
                        select
                        size="small"
                        label="Canal"
                        value={draft.recurso}
                        onChange={(event) =>
                          updateCanalDraft(contacto.id, {
                            recurso: event.target.value as CanalRecurso,
                          })
                        }
                      >
                        <MenuItem value="telefonos">Teléfono</MenuItem>
                        <MenuItem value="correos">Correo</MenuItem>
                        <MenuItem value="redes-sociales">Red social</MenuItem>
                      </TextField>

                      {draft.recurso === "telefonos" ? (
                        <>
                          <TextField
                            size="small"
                            label="Número"
                            value={draft.numero}
                            onChange={(event) =>
                              updateCanalDraft(contacto.id, { numero: event.target.value })
                            }
                          />
                          <TextField
                            select
                            size="small"
                            label="Tipo"
                            value={draft.tipoTelefono}
                            onChange={(event) =>
                              updateCanalDraft(contacto.id, {
                                tipoTelefono: event.target.value as TelefonoTipo,
                              })
                            }
                          >
                            {TELEFONO_TIPO_OPTIONS.map((option) => (
                              <MenuItem key={option.value} value={option.value}>
                                {option.label}
                              </MenuItem>
                            ))}
                          </TextField>
                        </>
                      ) : draft.recurso === "correos" ? (
                        <>
                          <TextField
                            size="small"
                            label="Usuario"
                            value={draft.usuario}
                            onChange={(event) =>
                              updateCanalDraft(contacto.id, { usuario: event.target.value })
                            }
                          />
                          <TextField
                            select
                            size="small"
                            label="Dominio"
                            value={draft.dominio}
                            onChange={(event) =>
                              updateCanalDraft(contacto.id, { dominio: event.target.value })
                            }
                          >
                            <MenuItem value="gmail">gmail</MenuItem>
                            <MenuItem value="hotmail">hotmail</MenuItem>
                            <MenuItem value="outlook">outlook</MenuItem>
                            <MenuItem value="yahoo">yahoo</MenuItem>
                            <MenuItem value="otro">otro</MenuItem>
                          </TextField>
                          {draft.dominio === "otro" && (
                            <TextField
                              size="small"
                              label="Dominio (otro)"
                              value={draft.dominioOtro}
                              onChange={(event) =>
                                updateCanalDraft(contacto.id, { dominioOtro: event.target.value })
                              }
                            />
                          )}
                        </>
                      ) : (
                        <>
                          <TextField
                            select
                            size="small"
                            label="Red"
                            value={draft.tipoRed}
                            onChange={(event) =>
                              updateCanalDraft(contacto.id, { tipoRed: event.target.value })
                            }
                          >
                            {RED_SOCIAL_OPTIONS.map((option) => (
                              <MenuItem key={option.value} value={option.value}>
                                {option.label}
                              </MenuItem>
                            ))}
                          </TextField>
                          <TextField
                            size="small"
                            label="URL / usuario"
                            value={draft.url}
                            onChange={(event) =>
                              updateCanalDraft(contacto.id, { url: event.target.value })
                            }
                          />
                        </>
                      )}

                      <Button
                        variant="outlined"
                        size="small"
                        disabled={busy}
                        onClick={() => handleAgregarCanal(contacto.id)}
                      >
                        Agregar canal
                      </Button>
                    </Box>
                  </Paper>
                );
              })}
            </Stack>
          </Paper>

          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Agregar contacto
            </Typography>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: { xs: "1fr", md: "1fr 1fr 1fr" },
                gap: 2,
                alignItems: "center",
              }}
            >
              <TextField
                label="Nombre"
                value={contactoDraft.nombre}
                onChange={(event) =>
                  setContactoDraft({ ...contactoDraft, nombre: event.target.value })
                }
              />
              <TextField
                select
                label="Principal"
                value={contactoDraft.principal ? "true" : "false"}
                onChange={(event) =>
                  setContactoDraft({ ...contactoDraft, principal: event.target.value === "true" })
                }
              >
                <MenuItem value="false">No</MenuItem>
                <MenuItem value="true">Sí</MenuItem>
              </TextField>
              <Button variant="contained" disabled={busy} onClick={handleCrearContacto}>
                Agregar contacto
              </Button>
            </Box>
          </Paper>
        </Stack>
      )}

      {tab === 2 && (
        <Stack spacing={3}>
          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Cuentas bancarias
            </Typography>
            {cuentasList.query.isLoading && <CircularProgress size={24} />}
            {!cuentasList.query.isLoading && cuentas.length === 0 && (
              <Typography color="text.secondary">Sin cuentas registradas.</Typography>
            )}
            <Stack spacing={2} sx={{ mt: 2 }}>
              {cuentas.map((cuenta) => (
                <Paper key={cuenta.id} variant="outlined" sx={{ p: 2 }}>
                  <Stack
                    direction={{ xs: "column", sm: "row" }}
                    justifyContent="space-between"
                    spacing={2}
                  >
                    <Box>
                      <Typography variant="subtitle1">
                        {cuenta.banco_nombre} · {cuenta.titular}
                        {cuenta.principal && (
                          <Chip size="small" label="Principal" sx={{ ml: 1 }} />
                        )}
                      </Typography>
                      <RevealField
                        entidad="prensa.CuentaBancaria"
                        id={cuenta.id}
                        campo="clabe"
                        masked={cuenta.clabe_enmascarada}
                        label="CLABE"
                      />
                      {cuenta.tarjeta_enmascarada && (
                        <RevealField
                          entidad="prensa.CuentaBancaria"
                          id={cuenta.id}
                          campo="tarjeta"
                          masked={cuenta.tarjeta_enmascarada}
                          label="Tarjeta"
                        />
                      )}
                      <Typography variant="caption" color="text.secondary">
                        RFC: {cuenta.rfc ?? "—"} · {cuenta.activa ? "Activa" : "Inactiva"}
                      </Typography>
                    </Box>
                    <Button
                      color="error"
                      variant="text"
                      disabled={busy}
                      onClick={() => handleDeleteCuenta(cuenta.id)}
                    >
                      Eliminar
                    </Button>
                  </Stack>
                </Paper>
              ))}
            </Stack>
          </Paper>

          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Agregar cuenta
            </Typography>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" },
                gap: 2,
              }}
            >
              <TextField
                select
                label="Banco"
                value={cuentaDraft.banco}
                onChange={(event) => setCuentaDraft({ ...cuentaDraft, banco: event.target.value })}
              >
                <MenuItem value="">
                  <em>Selecciona…</em>
                </MenuItem>
                {bancos.map((banco) => (
                  <MenuItem key={banco.clave} value={banco.clave}>
                    {banco.nombre}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Titular"
                value={cuentaDraft.titular}
                onChange={(event) =>
                  setCuentaDraft({ ...cuentaDraft, titular: event.target.value })
                }
              />
              <TextField
                label="RFC"
                value={cuentaDraft.rfc}
                onChange={(event) => setCuentaDraft({ ...cuentaDraft, rfc: event.target.value })}
              />
              <TextField
                label="CLABE (18 dígitos)"
                value={cuentaDraft.clabe}
                onChange={(event) => setCuentaDraft({ ...cuentaDraft, clabe: event.target.value })}
              />
              <TextField
                label="Tarjeta (opcional)"
                value={cuentaDraft.tarjeta}
                onChange={(event) =>
                  setCuentaDraft({ ...cuentaDraft, tarjeta: event.target.value })
                }
              />
              <TextField
                select
                label="Principal"
                value={cuentaDraft.principal ? "true" : "false"}
                onChange={(event) =>
                  setCuentaDraft({ ...cuentaDraft, principal: event.target.value === "true" })
                }
              >
                <MenuItem value="false">No</MenuItem>
                <MenuItem value="true">Sí</MenuItem>
              </TextField>
              <TextField
                select
                label="Estado"
                value={cuentaDraft.activa ? "true" : "false"}
                onChange={(event) =>
                  setCuentaDraft({ ...cuentaDraft, activa: event.target.value === "true" })
                }
              >
                <MenuItem value="true">Activa</MenuItem>
                <MenuItem value="false">Inactiva</MenuItem>
              </TextField>
            </Box>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ mt: 2 }}>
              <Button variant="contained" disabled={busy} onClick={handleCuenta}>
                Agregar cuenta
              </Button>
            </Stack>
          </Paper>
        </Stack>
      )}

      {tab === 3 && (
        <Stack spacing={3}>
          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Cambiar postura
            </Typography>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: { xs: "1fr", md: "1fr 2fr" },
                gap: 2,
              }}
            >
              <TextField
                select
                label="Nueva postura"
                value={posturaSeleccionada}
                onChange={(event) => setPosturaDraft(event.target.value as Postura)}
              >
                {POSTURA_OPTIONS.map((option) => (
                  <MenuItem key={option.value} value={option.value}>
                    {option.label}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Nota"
                value={notaDraft}
                onChange={(event) => setNotaDraft(event.target.value)}
              />
            </Box>
            <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
              <Button
                variant="contained"
                disabled={busy || posturaSeleccionada === medio.postura}
                onClick={handlePostura}
              >
                Registrar cambio
              </Button>
            </Stack>
          </Paper>

          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Historial
            </Typography>
            {historialList.query.isLoading && <CircularProgress size={24} />}
            {!historialList.query.isLoading && historial.length === 0 && (
              <Typography color="text.secondary">Sin cambios de postura registrados.</Typography>
            )}
            <Stack spacing={2} sx={{ mt: 2 }}>
              {historial.map((entry) => (
                <Box key={entry.id}>
                  <Typography variant="subtitle2">
                    {posturaLabel(entry.anterior)} → {posturaLabel(entry.nueva)}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {formatDate(entry.created_at)} · {entry.usuario_email ?? "Sistema"}
                    {entry.nota ? ` · ${entry.nota}` : ""}
                  </Typography>
                </Box>
              ))}
            </Stack>
          </Paper>
        </Stack>
      )}
    </Box>
  );
}
