<script lang="ts">
	import { onMount } from 'svelte';
	import { apiFetch, ApiError } from '$lib/api';
	import type { User, UserRole } from '$lib/types';
	import { UserPlus } from 'lucide-svelte';

	let users = $state<User[]>([]);
	let loading = $state(true);
	let errorMsg = $state('');
	let successMsg = $state('');

	let email = $state('');
	let fullName = $state('');
	let department = $state('');
	let role = $state<UserRole>('employee');
	let password = $state('');
	let creating = $state(false);

	async function loadUsers() {
		loading = true;
		errorMsg = '';
		try {
			users = await apiFetch<User[]>('/api/users');
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'Acceso restringido a administradores.';
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		loadUsers();
	});

	async function handleCreateUser(event: SubmitEvent) {
		event.preventDefault();
		creating = true;
		errorMsg = '';
		successMsg = '';
		try {
			await apiFetch('/api/users', {
				method: 'POST',
				body: JSON.stringify({
					email,
					full_name: fullName,
					department: department || 'General',
					role,
					password
				})
			});
			email = '';
			fullName = '';
			department = '';
			role = 'employee';
			password = '';
			successMsg = 'Perfil creado correctamente.';
			await loadUsers();
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo crear el usuario.';
		} finally {
			creating = false;
		}
	}

	async function toggleActive(u: User) {
		errorMsg = '';
		try {
			await apiFetch(`/api/users/${u.id}`, {
				method: 'PATCH',
				body: JSON.stringify({ is_active: !u.is_active })
			});
			await loadUsers();
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo actualizar el usuario.';
		}
	}
</script>

<div class="space-y-6">
	<div>
		<h1 class="text-2xl font-bold text-slate-900">Gestión de Perfiles</h1>
		<p class="text-sm text-slate-600">
			Creá perfiles para empleados que necesiten tickets con permisos y para el equipo de Sistemas.
		</p>
	</div>

	{#if errorMsg}
		<div class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{errorMsg}</div>
	{/if}
	{#if successMsg}
		<div class="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
			{successMsg}
		</div>
	{/if}

	<div class="grid gap-6 lg:grid-cols-3">
		<div class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs lg:col-span-2">
			{#if loading}
				<div class="p-6 text-center text-sm text-slate-500">Cargando usuarios...</div>
			{:else}
				<div class="overflow-x-auto">
					<table class="min-w-full divide-y divide-slate-200 text-left text-sm">
						<thead class="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
							<tr>
								<th class="px-4 py-3">Usuario</th>
								<th class="px-4 py-3">Sector</th>
								<th class="px-4 py-3">Rol</th>
								<th class="px-4 py-3">Estado</th>
								<th class="px-4 py-3"></th>
							</tr>
						</thead>
						<tbody class="divide-y divide-slate-100">
							{#each users as u}
								<tr class="hover:bg-slate-50/70">
									<td class="px-4 py-3">
										<p class="font-medium text-slate-900">{u.full_name}</p>
										<p class="text-xs text-slate-500">{u.email}</p>
									</td>
									<td class="px-4 py-3 text-slate-700">{u.department}</td>
									<td class="px-4 py-3 text-xs font-semibold text-slate-700">
										{u.role === 'admin' ? 'Admin TI' : u.role === 'it_staff' ? 'Sistemas' : 'Empleado'}
									</td>
									<td class="px-4 py-3 text-xs">
										<span
											class={`rounded-full px-2.5 py-0.5 font-medium ${
												u.is_active ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'
											}`}
										>
											{u.is_active ? 'Activo' : 'Inactivo'}
										</span>
									</td>
									<td class="px-4 py-3 text-right text-xs">
										<button
											type="button"
											onclick={() => toggleActive(u)}
											class="font-medium text-indigo-600 hover:underline"
										>
											{u.is_active ? 'Desactivar' : 'Activar'}
										</button>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			{/if}
		</div>

		<form
			onsubmit={handleCreateUser}
			class="h-fit space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
		>
			<h2 class="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-700">
				<UserPlus class="h-4 w-4 text-slate-500" />
				Crear Perfil
			</h2>

			<div>
				<label for="u-name" class="mb-1 block text-xs font-medium text-slate-600">Nombre completo *</label>
				<input
					id="u-name"
					type="text"
					required
					bind:value={fullName}
					class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
				/>
			</div>

			<div>
				<label for="u-email" class="mb-1 block text-xs font-medium text-slate-600">Email *</label>
				<input
					id="u-email"
					type="email"
					required
					bind:value={email}
					placeholder="usuario@empresa.local"
					class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
				/>
			</div>

			<div>
				<label for="u-dept" class="mb-1 block text-xs font-medium text-slate-600">Sector *</label>
				<input
					id="u-dept"
					type="text"
					required
					bind:value={department}
					placeholder="Ej. Contabilidad"
					class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
				/>
			</div>

			<div>
				<label for="u-role" class="mb-1 block text-xs font-medium text-slate-600">Rol *</label>
				<select
					id="u-role"
					bind:value={role}
					class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
				>
					<option value="employee">Empleado (tickets con permisos)</option>
					<option value="it_staff">Sistemas (gestiona tickets y hardware)</option>
					<option value="admin">Administrador (total + usuarios)</option>
				</select>
			</div>

			<div>
				<label for="u-pass" class="mb-1 block text-xs font-medium text-slate-600">
					Contraseña inicial *
				</label>
				<input
					id="u-pass"
					type="password"
					required
					minlength="6"
					bind:value={password}
					class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
				/>
			</div>

			<button
				type="submit"
				disabled={creating}
				class="w-full rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
			>
				{creating ? 'Creando...' : 'Crear usuario'}
			</button>
		</form>
	</div>
</div>
