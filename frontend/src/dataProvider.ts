import type {
  BaseKey,
  BaseRecord,
  CreateParams,
  CreateResponse,
  CrudFilter,
  CrudSort,
  DataProvider,
  DeleteOneParams,
  DeleteOneResponse,
  GetListParams,
  GetListResponse,
  GetOneParams,
  GetOneResponse,
  Pagination,
  UpdateParams,
  UpdateResponse,
} from "@refinedev/core";

import { apiClient, API_BASE_URL } from "./lib/api";

interface PaginatedPayload<TData> {
  results?: TData[];
  count?: number;
}

export function buildResourceUrl(resource: string, id?: BaseKey): string {
  const base = `/${resource.replace(/^\/+/, "").replace(/\/+$/, "")}`;
  return id === undefined ? `${base}/` : `${base}/${id}/`;
}

function unwrapList<TData>(payload: unknown): GetListResponse<TData> {
  if (Array.isArray(payload)) {
    const rows = payload as TData[];
    return { data: rows, total: rows.length };
  }

  const paginated = payload as PaginatedPayload<TData>;
  const rows = paginated.results ?? [];

  return { data: rows, total: paginated.count ?? rows.length };
}

function hasValue(value: unknown): boolean {
  return value !== undefined && value !== null && value !== "";
}

function toQueryParams(
  pagination?: Pagination,
  sorters?: CrudSort[],
  filters?: CrudFilter[],
): Record<string, unknown> {
  const params: Record<string, unknown> = {};

  if (pagination?.currentPage) {
    params.page = pagination.currentPage;
  }
  if (pagination?.pageSize) {
    params.page_size = pagination.pageSize;
  }

  for (const filter of filters ?? []) {
    if ("field" in filter && hasValue(filter.value)) {
      params[filter.field] = filter.value;
    }
  }

  if (sorters && sorters.length > 0) {
    const [{ field, order }] = sorters;
    params.ordering = order === "desc" ? `-${field}` : field;
  }

  return params;
}

export const dataProvider: DataProvider = {
  getApiUrl: () => API_BASE_URL,

  getList: async <TData extends BaseRecord = BaseRecord>({
    resource,
    pagination,
    sorters,
    filters,
  }: GetListParams): Promise<GetListResponse<TData>> => {
    const { data } = await apiClient.get(buildResourceUrl(resource), {
      params: toQueryParams(pagination, sorters, filters),
    });

    return unwrapList<TData>(data);
  },

  getOne: async <TData extends BaseRecord = BaseRecord>({
    resource,
    id,
  }: GetOneParams): Promise<GetOneResponse<TData>> => {
    const { data } = await apiClient.get<TData>(buildResourceUrl(resource, id));

    return { data };
  },

  create: async <TData extends BaseRecord = BaseRecord, TVariables = Record<string, unknown>>({
    resource,
    variables,
  }: CreateParams<TVariables>): Promise<CreateResponse<TData>> => {
    const { data } = await apiClient.post<TData>(buildResourceUrl(resource), variables);

    return { data };
  },

  update: async <TData extends BaseRecord = BaseRecord, TVariables = Record<string, unknown>>({
    resource,
    id,
    variables,
  }: UpdateParams<TVariables>): Promise<UpdateResponse<TData>> => {
    const { data } = await apiClient.patch<TData>(buildResourceUrl(resource, id), variables);

    return { data };
  },

  deleteOne: async <TData extends BaseRecord = BaseRecord, TVariables = Record<string, unknown>>({
    resource,
    id,
    variables,
  }: DeleteOneParams<TVariables>): Promise<DeleteOneResponse<TData>> => {
    const { data } = await apiClient.delete<TData>(buildResourceUrl(resource, id), {
      data: variables,
    });

    return { data };
  },
};
