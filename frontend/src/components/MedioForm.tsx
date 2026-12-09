import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import {
  describeApiError,
  ESTATUS_OPTIONS,
  fetchLocalidades,
  fetchMunicipios,
  fetchRubros,
  fetchTiposMedio,
  getCurrentUserId,
  POSTURA_OPTIONS,
  RECURRENCIA_OPTIONS,
  type Estatus,
  type Localidad,
  type Medio,
  type MedioPayload,
  type Municipio,
  type Postura,
  type Recurrencia,
  type Rubro,
  type TipoMedio,
} from "../lib/prensa";

interface FormValues {
  nombre: string;
  tipo_medio: string;
  rubro: string;
  responsable: string;
  municipio: string;
  localidad: string;
  postura: Postura;
  estatus: Estatus;
  monto_base: string;
  dia_pago: string;
  recurrencia: Recurrencia;
  mes_inicio: string;
}

interface MedioFormProps {
  initial?: Medio | null;
  submitting: boolean;
  error: string | null;
  onSubmit: (payload: MedioPayload) => void;
  onCancel: () => void;
}

function toFormValues(medio: Medio | null, responsableDefault: string): FormValues {
  return {
    nombre: medio?.nombre ?? "",
    tipo_medio: medio?.tipo_medio ?? "",
    rubro: medio?.rubro ?? "",
    responsable: medio?.responsable ?? responsableDefault,
    municipio: medio?.municipio ?? "",
    localidad: medio?.localidad ?? "",
    postura: medio?.postura ?? "neutral",
    estatus: medio?.estatus ?? "prospecto",
    monto_base: medio?.monto_base ?? "",
    dia_pago: medio?.dia_pago != null ? String(medio.dia_pago) : "",
    recurrencia: medio?.recurrencia ?? "mensual",
    mes_inicio: medio?.mes_inicio ?? "",
  };
}

export function MedioForm({ initial, submitting, error, onSubmit, onCancel }: MedioFormProps) {
  const responsableDefault = getCurrentUserId() ?? "";
  const defaults = useMemo(
    () => toFormValues(initial ?? null, responsableDefault),
    [initial, responsableDefault],
  );

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<FormValues>({ values: defaults });

  const municipio = watch("municipio");
  const localidad = watch("localidad");

  const [tipos, setTipos] = useState<TipoMedio[]>([]);
  const [rubros, setRubros] = useState<Rubro[]>([]);
  const [municipios, setMunicipios] = useState<Municipio[]>([]);
  const [localidades, setLocalidades] = useState<Localidad[]>([]);
  const [catalogsError, setCatalogsError] = useState<string | null>(null);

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
          setCatalogsError(describeApiError(requestError));
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!municipio) {
      setLocalidades([]);
      return;
    }
    let cancelled = false;
    fetchLocalidades(municipio)
      .then((rows) => {
        if (!cancelled) {
          setLocalidades(rows);
        }
      })
      .catch((requestError: unknown) => {
        if (!cancelled) {
          setCatalogsError(describeApiError(requestError));
        }
      });
    return () => {
      cancelled = true;
    };
  }, [municipio]);

  useEffect(() => {
    if (!localidad || localidades.length === 0) {
      return;
    }
    if (!localidades.some((item) => item.cvegeo === localidad)) {
      setValue("localidad", "");
    }
  }, [localidades, localidad, setValue]);

  const submit = handleSubmit((values) => {
    const payload: MedioPayload = {
      nombre: values.nombre.trim(),
      tipo_medio: values.tipo_medio,
      rubro: values.rubro || null,
      responsable: values.responsable.trim(),
      municipio: values.municipio,
      localidad: values.localidad || null,
      postura: values.postura,
      estatus: values.estatus,
      monto_base: values.monto_base === "" ? null : values.monto_base,
      dia_pago: values.dia_pago === "" ? null : Number(values.dia_pago),
      recurrencia: values.recurrencia,
      mes_inicio: values.mes_inicio === "" ? null : values.mes_inicio,
    };
    onSubmit(payload);
  });

  return (
    <Box component="form" onSubmit={submit} noValidate>
      <Stack spacing={3}>
        <Typography variant="h5" component="h1">
          {initial ? `Editar ${initial.folio}` : "Nuevo medio"}
        </Typography>

        {error && <Alert severity="error">{error}</Alert>}
        {catalogsError && <Alert severity="warning">{catalogsError}</Alert>}

        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" },
            gap: 2,
          }}
        >
          <TextField
            label="Nombre"
            fullWidth
            {...register("nombre", { required: "El nombre es obligatorio." })}
            error={Boolean(errors.nombre)}
            helperText={errors.nombre?.message}
          />

          <TextField
            select
            label="Tipo de medio"
            fullWidth
            {...register("tipo_medio", { required: "Selecciona un tipo." })}
            error={Boolean(errors.tipo_medio)}
            helperText={errors.tipo_medio?.message}
          >
            <MenuItem value="">
              <em>Selecciona…</em>
            </MenuItem>
            {tipos.map((tipo) => (
              <MenuItem key={tipo.id} value={tipo.id}>
                {tipo.nombre}
              </MenuItem>
            ))}
          </TextField>

          <TextField select label="Rubro" fullWidth {...register("rubro")}>
            <MenuItem value="">
              <em>Sin rubro</em>
            </MenuItem>
            {rubros.map((rubro) => (
              <MenuItem key={rubro.id} value={rubro.id}>
                {rubro.nombre}
              </MenuItem>
            ))}
          </TextField>

          <TextField
            label="Responsable (UUID de usuario)"
            fullWidth
            {...register("responsable", {
              required: "El responsable es obligatorio.",
            })}
            error={Boolean(errors.responsable)}
            helperText={
              errors.responsable?.message ?? "Identificador del usuario responsable de pago."
            }
          />

          <TextField
            select
            label="Municipio"
            fullWidth
            {...register("municipio", { required: "Selecciona un municipio." })}
            error={Boolean(errors.municipio)}
            helperText={errors.municipio?.message}
          >
            <MenuItem value="">
              <em>Selecciona…</em>
            </MenuItem>
            {municipios.map((item) => (
              <MenuItem key={item.cvegeo} value={item.cvegeo}>
                {item.nombre}
              </MenuItem>
            ))}
          </TextField>

          <TextField select label="Localidad" fullWidth {...register("localidad")}>
            <MenuItem value="">
              <em>Sin localidad</em>
            </MenuItem>
            {localidades.map((item) => (
              <MenuItem key={item.cvegeo} value={item.cvegeo}>
                {item.nombre}
              </MenuItem>
            ))}
          </TextField>

          <TextField select label="Postura" fullWidth {...register("postura")}>
            {POSTURA_OPTIONS.map((option) => (
              <MenuItem key={option.value} value={option.value}>
                {option.label}
              </MenuItem>
            ))}
          </TextField>

          <TextField select label="Estatus" fullWidth {...register("estatus")}>
            {ESTATUS_OPTIONS.map((option) => (
              <MenuItem key={option.value} value={option.value}>
                {option.label}
              </MenuItem>
            ))}
          </TextField>

          <TextField
            label="Monto base"
            type="number"
            fullWidth
            inputProps={{ step: "0.01", min: "0" }}
            {...register("monto_base")}
            helperText="Déjalo vacío si el medio no tiene pago mensual."
          />

          <TextField
            label="Día de pago"
            type="number"
            fullWidth
            inputProps={{ min: 1, max: 31 }}
            {...register("dia_pago")}
          />

          <TextField select label="Recurrencia" fullWidth {...register("recurrencia")}>
            {RECURRENCIA_OPTIONS.map((option) => (
              <MenuItem key={option.value} value={option.value}>
                {option.label}
              </MenuItem>
            ))}
          </TextField>

          <TextField
            label="Mes de inicio"
            type="date"
            fullWidth
            InputLabelProps={{ shrink: true }}
            {...register("mes_inicio")}
          />
        </Box>

        <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
          <Button type="submit" variant="contained" disabled={submitting}>
            {submitting ? "Guardando…" : "Guardar"}
          </Button>
          <Button variant="outlined" onClick={onCancel} disabled={submitting}>
            Cancelar
          </Button>
        </Stack>
      </Stack>
    </Box>
  );
}
