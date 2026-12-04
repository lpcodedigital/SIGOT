import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import Menu from "@mui/material/Menu";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import useMediaQuery from "@mui/material/useMediaQuery";
import { useTheme } from "@mui/material/styles";
import { DataGrid, type GridColDef, type GridRowSelectionModel } from "@mui/x-data-grid";
import { useGetIdentity, useTable, type CrudFilter } from "@refinedev/core";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router";

import type { AuthUser } from "../../authProvider";
import {
  archivarMedio,
  archivarMedios,
  describeApiError,
  desarchivarMedio,
  eliminarMedio,
  ESTATUS_OPTIONS,
  fetchMunicipios,
  fetchRubros,
  fetchTiposMedio,
  MEDIOS_RESOURCE,
  POSTURA_OPTIONS,
  type Medio,
  type Municipio,
  type Rubro,
  type TipoMedio,
} from "../../lib/prensa";

interface FilterDraft {
  folio: string;
  nombre: string;
  tipo: string;
  rubro: string;
  estatus: string;
  postura: string;
  municipio: string;
  archivado: string;
}

const EMPTY_FILTERS: FilterDraft = {
  folio: "",
  nombre: "",
  tipo: "",
  rubro: "",
  estatus: "",
  postura: "",
  municipio: "",
  archivado: "",
};

type Banner = { severity: "success" | "error" | "info"; message: string };

function buildFilters(draft: FilterDraft): CrudFilter[] {
  const filters: CrudFilter[] = [];
  const { folio, nombre, tipo, rubro, estatus, postura, municipio, archivado } = draft;

  if (folio.trim()) {
    filters.push({ field: "folio", operator: "contains", value: folio.trim() });
  }
  if (nombre.trim()) {
    filters.push({ field: "nombre", operator: "contains", value: nombre.trim() });
  }
  if (tipo) {
    filters.push({ field: "tipo", operator: "eq", value: tipo });
  }
  if (rubro) {
    filters.push({ field: "rubro", operator: "eq", value: rubro });
  }
  if (estatus) {
    filters.push({ field: "estatus", operator: "eq", value: estatus });
  }
  if (postura) {
    filters.push({ field: "postura", operator: "eq", value: postura });
  }
  if (municipio) {
    filters.push({ field: "municipio", operator: "eq", value: municipio });
  }
  if (archivado) {
    filters.push({ field: "archivado", operator: "eq", value: archivado === "true" });
  }

  return filters;
}

export function MedioList() {
  const navigate = useNavigate();
  const theme = useTheme();
  const isCompact = useMediaQuery(theme.breakpoints.down("md"));
  const { data: identity } = useGetIdentity<AuthUser>();
  const isAdmin = identity?.role === "admin";

  const {
    result,
    tableQuery,
    setFilters,
    setCurrentPage,
    setPageSize,
    currentPage,
    pageSize,
  } = useTable<Medio>({
    resource: MEDIOS_RESOURCE,
    syncWithLocation: false,
    pagination: { currentPage: 1, pageSize: 25 },
  });

  const [draft, setDraft] = useState<FilterDraft>(EMPTY_FILTERS);
  const [tipos, setTipos] = useState<TipoMedio[]>([]);
  const [rubros, setRubros] = useState<Rubro[]>([]);
  const [municipios, setMunicipios] = useState<Municipio[]>([]);
  const [banner, setBanner] = useState<Banner | null>(null);
  const [busy, setBusy] = useState<boolean>(false);
  const [selection, setSelection] = useState<GridRowSelectionModel>({
    type: "include",
    ids: new Set(),
  });
  const [menuAnchor, setMenuAnchor] = useState<HTMLElement | null>(null);
  const [menuRow, setMenuRow] = useState<Medio | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Medio | null>(null);
  const [folioConfirmacion, setFolioConfirmacion] = useState<string>("");
  const [deleteError, setDeleteError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchTiposMedio(), fetchRubros(), fetchMunicipios()])
      .then(([nextTipos, nextRubros, nextMunicipios]) => {
        if (!cancelled) {
          setTipos(nextTipos);
          setRubros(nextRubros);
          setMunicipios(nextMunicipios);
        }
      })
      .catch((requestError: unknown) => {
        if (!cancelled) {
          setBanner({ severity: "error", message: describeApiError(requestError) });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const rows = result.data;
  const total = result.total ?? 0;
  const selectedIds = Array.from(selection.ids).map((value) => String(value));

  const applyFilters = () => {
    setFilters(buildFilters(draft), "replace");
    setCurrentPage(1);
  };

  const clearFilters = () => {
    setDraft(EMPTY_FILTERS);
    setFilters([], "replace");
    setCurrentPage(1);
  };

  const closeMenu = () => {
    setMenuAnchor(null);
    setMenuRow(null);
  };

  const refresh = async () => {
    await tableQuery.refetch();
  };

  const handleArchivar = async (medio: Medio) => {
    setBusy(true);
    try {
      await archivarMedio(medio.id);
      setBanner({ severity: "success", message: `Medio ${medio.folio} archivado.` });
      await refresh();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleDesarchivar = async (medio: Medio) => {
    setBusy(true);
    try {
      await desarchivarMedio(medio.id);
      setBanner({ severity: "success", message: `Medio ${medio.folio} restaurado.` });
      await refresh();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const handleArchivarSeleccionados = async () => {
    if (selectedIds.length === 0) {
      return;
    }
    if (selectedIds.length > 20) {
      setBanner({ severity: "error", message: "No se pueden archivar más de 20 medios a la vez." });
      return;
    }
    setBusy(true);
    try {
      const archivados = await archivarMedios(selectedIds);
      setBanner({
        severity: "success",
        message: `${archivados} medio(s) archivados.`,
      });
      setSelection({ type: "include", ids: new Set() });
      await refresh();
    } catch (requestError) {
      setBanner({ severity: "error", message: describeApiError(requestError) });
    } finally {
      setBusy(false);
    }
  };

  const openDelete = (medio: Medio) => {
    setDeleteTarget(medio);
    setFolioConfirmacion("");
    setDeleteError(null);
  };

  const closeDelete = () => {
    setDeleteTarget(null);
    setFolioConfirmacion("");
    setDeleteError(null);
  };

  const confirmDelete = async () => {
    if (!deleteTarget) {
      return;
    }
    setBusy(true);
    setDeleteError(null);
    try {
      await eliminarMedio(deleteTarget.id, folioConfirmacion);
      setBanner({
        severity: "success",
        message: `Medio ${deleteTarget.folio} eliminado definitivamente.`,
      });
      closeDelete();
      await refresh();
    } catch (requestError) {
      setDeleteError(describeApiError(requestError));
    } finally {
      setBusy(false);
    }
  };

  const columns: GridColDef<Medio>[] = [
    { field: "folio", headerName: "Folio", width: 110, sortable: false, filterable: false },
    {
      field: "nombre",
      headerName: "Nombre",
      flex: 1,
      minWidth: 180,
      sortable: false,
      filterable: false,
    },
    {
      field: "tipo_medio_nombre",
      headerName: "Tipo",
      width: 130,
      sortable: false,
      filterable: false,
    },
    {
      field: "rubro_nombre",
      headerName: "Rubro",
      width: 130,
      sortable: false,
      filterable: false,
      valueGetter: (_value, row) => row.rubro_nombre ?? "—",
    },
    {
      field: "municipio_nombre",
      headerName: "Municipio",
      width: 140,
      sortable: false,
      filterable: false,
    },
    {
      field: "estatus_display",
      headerName: "Estatus",
      width: 120,
      sortable: false,
      filterable: false,
    },
    {
      field: "postura_display",
      headerName: "Postura",
      width: 110,
      sortable: false,
      filterable: false,
    },
    {
      field: "archivado",
      headerName: "Archivado",
      width: 110,
      sortable: false,
      filterable: false,
      renderCell: (params) =>
        params.row.archivado ? <Chip size="small" label="Sí" color="default" /> : null,
    },
    {
      field: "acciones",
      headerName: "Acciones",
      width: 120,
      sortable: false,
      filterable: false,
      disableColumnMenu: true,
      renderCell: (params) => (
        <Button
          size="small"
          onClick={(event) => {
            setMenuAnchor(event.currentTarget);
            setMenuRow(params.row);
          }}
        >
          Acciones
        </Button>
      ),
    },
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
            Directorio de medios
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {total} medio(s) registrados en la organización.
          </Typography>
        </Box>
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
          <Button variant="contained" onClick={() => navigate("/prensa/medios/create")}>
            Nuevo medio
          </Button>
          <Button
            variant="outlined"
            disabled={selectedIds.length === 0 || busy}
            onClick={handleArchivarSeleccionados}
          >
            Archivar seleccionados ({selectedIds.length})
          </Button>
        </Stack>
      </Stack>

      {banner && (
        <Alert severity={banner.severity} onClose={() => setBanner(null)} sx={{ mb: 2 }}>
          {banner.message}
        </Alert>
      )}

      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr", md: "repeat(4, 1fr)" },
          gap: 2,
          mb: 2,
        }}
      >
        <TextField
          label="Folio"
          size="small"
          value={draft.folio}
          onChange={(event) => setDraft({ ...draft, folio: event.target.value })}
        />
        <TextField
          label="Nombre"
          size="small"
          value={draft.nombre}
          onChange={(event) => setDraft({ ...draft, nombre: event.target.value })}
        />
        <TextField
          select
          label="Tipo"
          size="small"
          value={draft.tipo}
          onChange={(event) => setDraft({ ...draft, tipo: event.target.value })}
        >
          <MenuItem value="">Todos</MenuItem>
          {tipos.map((tipo) => (
            <MenuItem key={tipo.id} value={tipo.id}>
              {tipo.nombre}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          label="Rubro"
          size="small"
          value={draft.rubro}
          onChange={(event) => setDraft({ ...draft, rubro: event.target.value })}
        >
          <MenuItem value="">Todos</MenuItem>
          {rubros.map((rubro) => (
            <MenuItem key={rubro.id} value={rubro.id}>
              {rubro.nombre}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          label="Estatus"
          size="small"
          value={draft.estatus}
          onChange={(event) => setDraft({ ...draft, estatus: event.target.value })}
        >
          <MenuItem value="">Todos</MenuItem>
          {ESTATUS_OPTIONS.map((option) => (
            <MenuItem key={option.value} value={option.value}>
              {option.label}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          label="Postura"
          size="small"
          value={draft.postura}
          onChange={(event) => setDraft({ ...draft, postura: event.target.value })}
        >
          <MenuItem value="">Todas</MenuItem>
          {POSTURA_OPTIONS.map((option) => (
            <MenuItem key={option.value} value={option.value}>
              {option.label}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          label="Municipio"
          size="small"
          value={draft.municipio}
          onChange={(event) => setDraft({ ...draft, municipio: event.target.value })}
        >
          <MenuItem value="">Todos</MenuItem>
          {municipios.map((item) => (
            <MenuItem key={item.cvegeo} value={item.cvegeo}>
              {item.nombre}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          label="Visibilidad"
          size="small"
          value={draft.archivado}
          onChange={(event) => setDraft({ ...draft, archivado: event.target.value })}
        >
          <MenuItem value="">Activos</MenuItem>
          <MenuItem value="true">Archivados</MenuItem>
        </TextField>
      </Box>

      <Stack direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ mb: 2 }}>
        <Button variant="contained" onClick={applyFilters}>
          Aplicar filtros
        </Button>
        <Button variant="text" onClick={clearFilters}>
          Limpiar
        </Button>
      </Stack>

      <Box sx={{ width: "100%", height: 600 }}>
        <DataGrid<Medio>
          rows={rows}
          columns={columns}
          loading={tableQuery.isLoading}
          rowCount={total}
          paginationMode="server"
          paginationModel={{ page: currentPage - 1, pageSize }}
          onPaginationModelChange={(model) => {
            if (model.pageSize !== pageSize) {
              setPageSize(model.pageSize);
            }
            if (model.page !== currentPage - 1) {
              setCurrentPage(model.page + 1);
            }
          }}
          checkboxSelection
          disableRowSelectionOnClick
          rowSelectionModel={selection}
          onRowSelectionModelChange={(model) => setSelection(model)}
          columnVisibilityModel={{
            tipo_medio_nombre: !isCompact,
            rubro_nombre: !isCompact,
            municipio_nombre: !isCompact,
            postura_display: !isCompact,
          }}
          disableColumnFilter
          disableColumnSelector
          sx={{ width: "100%" }}
        />
      </Box>

      <Menu anchorEl={menuAnchor} open={Boolean(menuAnchor)} onClose={closeMenu}>
        <MenuItem
          onClick={() => {
            if (menuRow) {
              navigate(`/prensa/medios/show/${menuRow.id}`);
            }
            closeMenu();
          }}
        >
          Ver detalle
        </MenuItem>
        <MenuItem
          onClick={() => {
            if (menuRow) {
              navigate(`/prensa/medios/edit/${menuRow.id}`);
            }
            closeMenu();
          }}
        >
          Editar
        </MenuItem>
        {menuRow?.archivado ? (
          <MenuItem
            onClick={() => {
              if (menuRow) {
                void handleDesarchivar(menuRow);
              }
              closeMenu();
            }}
          >
            Restaurar
          </MenuItem>
        ) : (
          <MenuItem
            onClick={() => {
              if (menuRow) {
                void handleArchivar(menuRow);
              }
              closeMenu();
            }}
          >
            Archivar
          </MenuItem>
        )}
        {isAdmin && (
          <MenuItem
            onClick={() => {
              if (menuRow) {
                openDelete(menuRow);
              }
              closeMenu();
            }}
          >
            Eliminar definitivamente
          </MenuItem>
        )}
      </Menu>

      <Dialog open={Boolean(deleteTarget)} onClose={closeDelete} fullWidth maxWidth="sm">
        <DialogTitle>Eliminar medio definitivamente</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            Esta acción no se puede deshacer. Escribe el folio{" "}
            <strong>{deleteTarget?.folio}</strong> para confirmar la eliminación de{" "}
            {deleteTarget?.nombre}.
          </DialogContentText>
          {deleteTarget && !deleteTarget.archivado && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              El medio debe archivarse antes de eliminarse definitivamente.
            </Alert>
          )}
          {deleteError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {deleteError}
            </Alert>
          )}
          <TextField
            autoFocus
            fullWidth
            label="Folio de confirmación"
            value={folioConfirmacion}
            onChange={(event) => setFolioConfirmacion(event.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={closeDelete} disabled={busy}>
            Cancelar
          </Button>
          <Button
            color="error"
            variant="contained"
            onClick={confirmDelete}
            disabled={busy || !deleteTarget || folioConfirmacion !== deleteTarget.folio}
          >
            Eliminar
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
