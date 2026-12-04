import { isAxiosError } from "axios";

import { apiClient } from "./api";
import { getAccessToken } from "./tokenStore";

export const MEDIOS_RESOURCE = "prensa/medios";

export type Postura = "a_favor" | "neutral" | "en_contra";
export type Estatus = "activo" | "prospecto" | "sin_convenio" | "terminado";
export type Recurrencia =
  | "una_vez"
  | "mensual"
  | "bimestral"
  | "trimestral"
  | "semestral"
  | "anual";

export interface Medio {
  id: string;
  folio: string;
  nombre: string;
  tipo_medio: string;
  tipo_medio_nombre: string;
  rubro: string | null;
  rubro_nombre: string | null;
  responsable: string;
  responsable_email: string;
  municipio: string;
  municipio_nombre: string;
  localidad: string | null;
  localidad_nombre: string | null;
  postura: Postura;
  postura_display: string;
  estatus: Estatus;
  estatus_display: string;
  monto_base: string | null;
  dia_pago: number | null;
  recurrencia: Recurrencia;
  mes_inicio: string | null;
  archivado: boolean;
  created_at: string;
  updated_at: string;
}

export interface TipoMedio {
  id: string;
  nombre: string;
  activo: boolean;
}

export interface Rubro {
  id: string;
  nombre: string;
  descripcion: string;
}

export interface Banco {
  clave: string;
  nombre: string;
  activo: boolean;
}

export interface Municipio {
  cvegeo: string;
  nombre: string;
  estado: string;
  estado_nombre: string;
}

export interface Localidad {
  cvegeo: string;
  nombre: string;
  municipio: string;
  municipio_nombre: string;
}

export interface HistorialPostura {
  id: string;
  anterior: Postura;
  nueva: Postura;
  nota: string;
  usuario: string | null;
  usuario_email: string | null;
  created_at: string;
}

export interface CuentaBancaria {
  id: string;
  banco: string;
  banco_nombre: string;
  titular: string;
  rfc: string | null;
  clabe_enmascarada: string | null;
  clabe_last4: string;
  tarjeta_enmascarada: string | null;
  principal: boolean;
  activa: boolean;
  created_at: string;
  updated_at: string;
}

export interface MedioPayload {
  nombre: string;
  tipo_medio: string;
  rubro: string | null;
  responsable: string;
  municipio: string;
  localidad: string | null;
  postura: Postura;
  estatus: Estatus;
  monto_base: string | null;
  dia_pago: number | null;
  recurrencia: Recurrencia;
  mes_inicio: string | null;
}

export interface CuentaPayload {
  banco: string;
  titular: string;
  rfc: string | null;
  clabe: string;
  tarjeta: string | null;
  principal: boolean;
  activa: boolean;
}

export type TelefonoTipo = "casa" | "celular";

export interface TelefonoCanal {
  id: string;
  content_type: string;
  object_id: string;
  codigo_pais: string;
  numero: string;
  tipo: TelefonoTipo;
  proveedor: string;
  whatsapp: boolean;
  activo: boolean;
  principal: boolean;
}

export interface CorreoCanal {
  id: string;
  content_type: string;
  object_id: string;
  usuario: string;
  dominio: string;
  dominio_otro: string | null;
  activo: boolean;
  principal: boolean;
}

export interface RedSocialCanal {
  id: string;
  content_type: string;
  object_id: string;
  tipo: string;
  url_o_usuario: string;
  activo: boolean;
  principal: boolean;
}

export interface Contacto {
  id: string;
  nombre: string;
  principal: boolean;
  telefonos: TelefonoCanal[];
  correos: CorreoCanal[];
  redes: RedSocialCanal[];
  created_at: string;
  updated_at: string;
}

export interface ContactoPayload {
  nombre: string;
  principal: boolean;
}

export interface TelefonoPayload {
  codigo_pais: string;
  numero: string;
  tipo: TelefonoTipo;
  proveedor: string;
  whatsapp: boolean;
  principal: boolean;
}

export interface CorreoPayload {
  usuario: string;
  dominio: string;
  dominio_otro: string | null;
  principal: boolean;
}

export interface RedSocialPayload {
  tipo: string;
  url_o_usuario: string;
  principal: boolean;
}

export const CONTACTOS_OWNER = "prensa.contacto";

export const TELEFONO_TIPO_OPTIONS: { value: TelefonoTipo; label: string }[] = [
  { value: "celular", label: "Celular" },
  { value: "casa", label: "Casa" },
];

export const RED_SOCIAL_OPTIONS: { value: string; label: string }[] = [
  { value: "facebook", label: "Facebook" },
  { value: "instagram", label: "Instagram" },
  { value: "x", label: "X" },
  { value: "tiktok", label: "TikTok" },
  { value: "youtube", label: "YouTube" },
  { value: "sitio_web", label: "Sitio web" },
  { value: "otra", label: "Otra" },
];

export const POSTURA_OPTIONS: { value: Postura; label: string }[] = [
  { value: "a_favor", label: "A favor" },
  { value: "neutral", label: "Neutral" },
  { value: "en_contra", label: "En contra" },
];

export const ESTATUS_OPTIONS: { value: Estatus; label: string }[] = [
  { value: "activo", label: "Activo" },
  { value: "prospecto", label: "Prospecto" },
  { value: "sin_convenio", label: "Sin convenio" },
  { value: "terminado", label: "Terminado" },
];

export const RECURRENCIA_OPTIONS: { value: Recurrencia; label: string }[] = [
  { value: "una_vez", label: "Una vez" },
  { value: "mensual", label: "Mensual" },
];

interface Paginated<T> {
  count: number;
  results: T[];
}

async function getAll<T>(url: string, params?: Record<string, unknown>): Promise<T[]> {
  const { data } = await apiClient.get<Paginated<T> | T[]>(url, {
    params: { page_size: 200, ...params },
  });
  return Array.isArray(data) ? data : data.results;
}

export function fetchTiposMedio(): Promise<TipoMedio[]> {
  return getAll<TipoMedio>("/prensa/tipos-medio/");
}

export function fetchRubros(): Promise<Rubro[]> {
  return getAll<Rubro>("/prensa/rubros/");
}

export function fetchBancos(): Promise<Banco[]> {
  return getAll<Banco>("/catalogos/bancos/");
}

export function fetchMunicipios(): Promise<Municipio[]> {
  return getAll<Municipio>("/catalogos/municipios/");
}

export function fetchLocalidades(municipio: string): Promise<Localidad[]> {
  return getAll<Localidad>("/catalogos/localidades/", { municipio, page_size: 200 });
}

export async function crearMedio(payload: MedioPayload): Promise<Medio> {
  const { data } = await apiClient.post<Medio>("/prensa/medios/", payload);
  return data;
}

export async function actualizarMedio(id: string, payload: MedioPayload): Promise<Medio> {
  const { data } = await apiClient.patch<Medio>(`/prensa/medios/${id}/`, payload);
  return data;
}

export async function archivarMedio(id: string): Promise<void> {
  await apiClient.post(`/prensa/medios/${id}/archivar/`);
}

export async function desarchivarMedio(id: string): Promise<void> {
  await apiClient.post(`/prensa/medios/${id}/desarchivar/`);
}

export async function archivarMedios(ids: string[]): Promise<number> {
  const { data } = await apiClient.post<{ archivados: number }>(
    "/prensa/medios/archivar-multiple/",
    { ids },
  );
  return data.archivados;
}

export async function eliminarMedio(id: string, folioConfirmacion: string): Promise<void> {
  await apiClient.delete(`/prensa/medios/${id}/`, {
    data: { folio_confirmacion: folioConfirmacion },
  });
}

export async function cambiarPostura(
  id: string,
  postura: Postura,
  nota: string,
): Promise<void> {
  await apiClient.post(`/prensa/medios/${id}/postura/`, { postura, nota });
}

export function fetchHistorial(id: string): Promise<HistorialPostura[]> {
  return getAll<HistorialPostura>(`/prensa/medios/${id}/historial-postura/`);
}

export function fetchCuentas(id: string): Promise<CuentaBancaria[]> {
  return getAll<CuentaBancaria>(`/prensa/medios/${id}/cuentas/`);
}

export async function crearCuenta(id: string, payload: CuentaPayload): Promise<void> {
  await apiClient.post(`/prensa/medios/${id}/cuentas/`, payload);
}

export async function eliminarCuenta(id: string, cuentaId: string): Promise<void> {
  await apiClient.delete(`/prensa/medios/${id}/cuentas/${cuentaId}/`);
}

export function fetchContactos(id: string): Promise<Contacto[]> {
  return getAll<Contacto>(`/prensa/medios/${id}/contactos/`);
}

export async function crearContacto(id: string, payload: ContactoPayload): Promise<Contacto> {
  const { data } = await apiClient.post<Contacto>(`/prensa/medios/${id}/contactos/`, payload);
  return data;
}

export async function actualizarContacto(
  id: string,
  contactoId: string,
  payload: ContactoPayload,
): Promise<Contacto> {
  const { data } = await apiClient.patch<Contacto>(
    `/prensa/medios/${id}/contactos/${contactoId}/`,
    payload,
  );
  return data;
}

export async function eliminarContacto(id: string, contactoId: string): Promise<void> {
  await apiClient.delete(`/prensa/medios/${id}/contactos/${contactoId}/`);
}

export async function crearTelefonoContacto(
  contactoId: string,
  payload: TelefonoPayload,
): Promise<void> {
  await apiClient.post("/genericos/telefonos/", {
    content_type: CONTACTOS_OWNER,
    object_id: contactoId,
    ...payload,
  });
}

export async function crearCorreoContacto(
  contactoId: string,
  payload: CorreoPayload,
): Promise<void> {
  await apiClient.post("/genericos/correos/", {
    content_type: CONTACTOS_OWNER,
    object_id: contactoId,
    ...payload,
  });
}

export async function crearRedSocialContacto(
  contactoId: string,
  payload: RedSocialPayload,
): Promise<void> {
  await apiClient.post("/genericos/redes-sociales/", {
    content_type: CONTACTOS_OWNER,
    object_id: contactoId,
    ...payload,
  });
}

export async function eliminarCanal(
  recurso: "telefonos" | "correos" | "redes-sociales",
  canalId: string,
): Promise<void> {
  await apiClient.delete(`/genericos/${recurso}/${canalId}/`);
}

export async function revelarCampo(
  entidad: string,
  id: string,
  campo: string,
): Promise<string> {
  const { data } = await apiClient.post<{ valor: string }>("/reveal", {
    entidad,
    id,
    campo,
  });
  return data.valor;
}

function decodeBase64Url(input: string): string {
  const base64 = input.replace(/-/g, "+").replace(/_/g, "/");
  const padded = base64.padEnd(Math.ceil(base64.length / 4) * 4, "=");
  return atob(padded);
}

export function getCurrentUserId(): string | null {
  const token = getAccessToken();
  if (!token) {
    return null;
  }
  const parts = token.split(".");
  if (parts.length < 2) {
    return null;
  }
  try {
    const payload = JSON.parse(decodeBase64Url(parts[1])) as { user_id?: unknown };
    return typeof payload.user_id === "string" ? payload.user_id : null;
  } catch {
    return null;
  }
}

function extractMessage(data: unknown): string | null {
  if (data === null || data === undefined) {
    return null;
  }
  if (typeof data === "string") {
    return data;
  }
  if (typeof data !== "object") {
    return null;
  }
  const record = data as Record<string, unknown>;
  if (typeof record.detail === "string") {
    return record.detail;
  }
  for (const [key, value] of Object.entries(record)) {
    if (Array.isArray(value) && typeof value[0] === "string") {
      return `${key}: ${value[0]}`;
    }
    if (typeof value === "string") {
      return `${key}: ${value}`;
    }
  }
  return null;
}

export function describeApiError(error: unknown): string {
  if (isAxiosError(error)) {
    const message = extractMessage(error.response?.data);
    if (message) {
      return message;
    }
    if (error.response?.status) {
      return `Error ${error.response.status} al comunicarse con el servidor.`;
    }
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Error desconocido al comunicarse con el servidor.";
}
