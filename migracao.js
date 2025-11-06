// migracao.js - Sistema Simples de Migração de Dados
// Coloque este arquivo na mesma pasta do seu sistema

class MigracaoDados {
    constructor() {
        this.usuarioLogado = JSON.parse(localStorage.getItem('usuarioLogado'));
        this.baseURL = 'http://localhost:5000/api'; // Altere se necessário
    }

    // Verificar se usuário está logado
    verificarLogin() {
        if (!this.usuarioLogado) {
            alert('⚠️ Faça login primeiro para migrar os dados!');
            window.location.href = 'index.html';
            return false;
        }
        return true;
    }

    // Mostrar status da migração
    mostrarStatus(mensagem, tipo = 'info') {
        console.log(`[MIGRAÇÃO] ${mensagem}`);
        
        // Criar notificação na tela
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            border-radius: 8px;
            color: white;
            font-weight: bold;
            z-index: 10000;
            max-width: 300px;
            background: ${tipo === 'success' ? '#28a745' : tipo === 'error' ? '#dc3545' : '#007bff'};
        `;
        notification.textContent = mensagem;
        document.body.appendChild(notification);

        // Remover após 5 segundos
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }

    // Migrar serviços
    async migrarServicos() {
        try {
            const servicos = JSON.parse(localStorage.getItem('servicos')) || [];
            
            if (servicos.length === 0) {
                this.mostrarStatus('Nenhum serviço para migrar', 'info');
                return;
            }

            this.mostrarStatus(`Migrando ${servicos.length} serviços...`);

            for (let servico of servicos) {
                const servicoData = {
                    nome: servico.nome,
                    categoria: servico.categoria,
                    descricao: servico.descricao,
                    valor: servico.valor,
                    duracao_minutos: 60, // Valor padrão
                    status: servico.status,
                    foto: servico.foto || '',
                    usuario_id: this.usuarioLogado.id
                };

                const response = await fetch(`${this.baseURL}/servicos`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(servicoData)
                });

                if (!response.ok) {
                    throw new Error(`Erro ao migrar serviço: ${servico.nome}`);
                }
            }

            this.mostrarStatus(`✅ ${servicos.length} serviços migrados com sucesso!`, 'success');
            
        } catch (error) {
            this.mostrarStatus(`❌ Erro ao migrar serviços: ${error.message}`, 'error');
        }
    }

    // Migrar clientes
    async migrarClientes() {
        try {
            const clientes = JSON.parse(localStorage.getItem('clientes')) || [];
            
            if (clientes.length === 0) {
                this.mostrarStatus('Nenhum cliente para migrar', 'info');
                return;
            }

            this.mostrarStatus(`Migrando ${clientes.length} clientes...`);

            for (let cliente of clientes) {
                const clienteData = {
                    nome: cliente.nome,
                    email: cliente.email || '',
                    telefone: cliente.telefone,
                    data_nascimento: cliente.dataNascimento || '',
                    observacoes: cliente.observacoes || '',
                    usuario_id: this.usuarioLogado.id
                };

                const response = await fetch(`${this.baseURL}/clientes`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(clienteData)
                });

                if (!response.ok) {
                    throw new Error(`Erro ao migrar cliente: ${cliente.nome}`);
                }
            }

            this.mostrarStatus(`✅ ${clientes.length} clientes migrados com sucesso!`, 'success');
            
        } catch (error) {
            this.mostrarStatus(`❌ Erro ao migrar clientes: ${error.message}`, 'error');
        }
    }

    // Migrar agendamentos (precisa de clientes e serviços já migrados)
    async migrarAgendamentos() {
        try {
            const agendamentos = JSON.parse(localStorage.getItem('agendamentos')) || [];
            
            if (agendamentos.length === 0) {
                this.mostrarStatus('Nenhum agendamento para migrar', 'info');
                return;
            }

            this.mostrarStatus(`Migrando ${agendamentos.length} agendamentos...`);

            // Primeiro, buscar IDs dos clientes e serviços do banco
            const [clientesResponse, servicosResponse] = await Promise.all([
                fetch(`${this.baseURL}/clientes`),
                fetch(`${this.baseURL}/servicos`)
            ]);

            const clientesDB = await clientesResponse.json();
            const servicosDB = await servicosResponse.json();

            for (let agendamento of agendamentos) {
                // Encontrar IDs correspondentes no banco
                const clienteDB = clientesDB.find(c => c.nome === agendamento.nomeCliente);
                const servicoDB = servicosDB.find(s => s.nome === agendamento.servico);

                if (!clienteDB || !servicoDB) {
                    console.warn(`Agendamento ignorado - cliente ou serviço não encontrado: ${agendamento.nomeCliente}`);
                    continue;
                }

                const agendamentoData = {
                    cliente_id: clienteDB.id,
                    servico_id: servicoDB.id,
                    usuario_id: this.usuarioLogado.id,
                    data_agendamento: agendamento.data || new Date().toISOString().split('T')[0],
                    hora_agendamento: agendamento.hora || '12:00',
                    valor: agendamento.valor || servicoDB.valor,
                    status: agendamento.status || 'confirmado',
                    observacoes: agendamento.observacoes || ''
                };

                const response = await fetch(`${this.baseURL}/agendamentos`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(agendamentoData)
                });

                if (!response.ok) {
                    throw new Error(`Erro ao migrar agendamento`);
                }
            }

            this.mostrarStatus(`✅ ${agendamentos.length} agendamentos migrados com sucesso!`, 'success');
            
        } catch (error) {
            this.mostrarStatus(`❌ Erro ao migrar agendamentos: ${error.message}`, 'error');
        }
    }

    // Migrar configurações
    async migrarConfiguracoes() {
        try {
            const configuracoes = JSON.parse(localStorage.getItem('configuracoes')) || {};
            
            if (Object.keys(configuracoes).length === 0) {
                this.mostrarStatus('Nenhuma configuração para migrar', 'info');
                return;
            }

            this.mostrarStatus('Migrando configurações...');

            const response = await fetch(`${this.baseURL}/configuracoes`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(configuracoes)
            });

            if (!response.ok) {
                throw new Error('Erro ao migrar configurações');
            }

            this.mostrarStatus('✅ Configurações migradas com sucesso!', 'success');
            
        } catch (error) {
            this.mostrarStatus(`❌ Erro ao migrar configurações: ${error.message}`, 'error');
        }
    }

    // Migração completa
    async migrarTudo() {
        if (!this.verificarLogin()) return;

        this.mostrarStatus('🚀 Iniciando migração completa...');

        try {
            // Ordem importante: serviços → clientes → agendamentos → configurações
            await this.migrarServicos();
            await this.migrarClientes();
            await this.migrarAgendamentos();
            await this.migrarConfiguracoes();

            this.mostrarStatus('🎉 Migração concluída com sucesso!', 'success');
            
            // Opcional: limpar localStorage após migração bem-sucedida
            if (confirm('Migração concluída! Deseja limpar os dados antigos do localStorage?')) {
                this.limparDadosAntigos();
            }

        } catch (error) {
            this.mostrarStatus(`❌ Erro na migração: ${error.message}`, 'error');
        }
    }

    // Limpar dados antigos do localStorage (opcional)
    limparDadosAntigos() {
        localStorage.removeItem('servicos');
        localStorage.removeItem('clientes');
        localStorage.removeItem('agendamentos');
        localStorage.removeItem('configuracoes');
        this.mostrarStatus('🗑️ Dados antigos removidos do localStorage', 'info');
    }

    // Verificar quais dados existem para migração
    verificarDadosParaMigrar() {
        const servicos = JSON.parse(localStorage.getItem('servicos')) || [];
        const clientes = JSON.parse(localStorage.getItem('clientes')) || [];
        const agendamentos = JSON.parse(localStorage.getItem('agendamentos')) || [];
        const configuracoes = JSON.parse(localStorage.getItem('configuracoes')) || {};

        const dados = {
            servicos: servicos.length,
            clientes: clientes.length,
            agendamentos: agendamentos.length,
            configuracoes: Object.keys(configuracoes).length
        };

        return dados;
    }
}

// =====================
// USO SIMPLES
// =====================

// Criar instância global
const migracao = new MigracaoDados();

// Função para iniciar migração (chame esta função de um botão)
function iniciarMigracao() {
    if (confirm('Deseja migrar todos os dados do localStorage para o banco de dados?')) {
        migracao.migrarTudo();
    }
}

// Função para ver dados disponíveis para migração
function verificarDados() {
    const dados = migracao.verificarDadosParaMigrar();
    
    const mensagem = `
        📊 Dados encontrados para migração:
        • Serviços: ${dados.servicos}
        • Clientes: ${dados.clientes} 
        • Agendamentos: ${dados.agendamentos}
        • Configurações: ${dados.configuracoes}
    `;
    
    alert(mensagem);
}

// Adicionar botões de migração automaticamente (opcional)
function adicionarBotoesMigracao() {
    // Verificar se já estamos em uma página do sistema (não login/cadastro)
    if (window.location.pathname.includes('index.html') || 
        window.location.pathname.includes('cadastro.html')) {
        return;
    }

    // Criar container para botões
    const container = document.createElement('div');
    container.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        z-index: 9999;
        display: flex;
        flex-direction: column;
        gap: 10px;
    `;

    // Botão Verificar Dados
    const btnVerificar = document.createElement('button');
    btnVerificar.textContent = '📊 Ver Dados';
    btnVerificar.onclick = verificarDados;
    btnVerificar.style.cssText = `
        padding: 10px 15px;
        background: #17a2b8;
        color: white;
        border: none;
        border-radius: 5px;
        cursor: pointer;
        font-size: 12px;
    `;

    // Botão Migrar Tudo
    const btnMigrar = document.createElement('button');
    btnMigrar.textContent = '🚀 Migrar Tudo';
    btnMigrar.onclick = iniciarMigracao;
    btnMigrar.style.cssText = `
        padding: 10px 15px;
        background: #28a745;
        color: white;
        border: none;
        border-radius: 5px;
        cursor: pointer;
        font-size: 12px;
    `;

    container.appendChild(btnVerificar);
    container.appendChild(btnMigrar);
    document.body.appendChild(container);
}

// Inicializar automaticamente quando a página carregar
document.addEventListener('DOMContentLoaded', function() {
    adicionarBotoesMigracao();
});

// Também disponível via console
console.log(`
💡 MIGRAÇÃO DE DADOS DISPONÍVEL

No console, você pode usar:
• migracao.migrarTudo()      - Migrar tudo
• migracao.verificarDadosParaMigrar() - Ver dados disponíveis
• iniciarMigracao()          - Iniciar migração
• verificarDados()           - Ver dados para migrar

Ou use os botões no canto inferior direito da tela!
`);
// migracao.js - Sistema Simples de Migração
class MigradorDados {
    constructor() {
        this.baseURL = window.location.origin + '/api';
        this.usuario = JSON.parse(localStorage.getItem('usuarioLogado'));
    }

    // Mostrar mensagem simples
    mostrarMsg(texto, tipo = 'info') {
        console.log(`[MIGRAÇÃO] ${texto}`);
        const cores = { success: '#28a745', error: '#dc3545', info: '#17a2b8' };
        
        const div = document.createElement('div');
        div.innerHTML = `
            <div style="
                position: fixed; top: 20px; right: 20px; 
                padding: 15px; background: ${cores[tipo]}; color: white;
                border-radius: 8px; z-index: 10000; max-width: 300px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            ">
                <strong>${tipo === 'success' ? '✅' : tipo === 'error' ? '❌' : 'ℹ️'}</strong>
                ${texto}
            </div>
        `;
        document.body.appendChild(div);
        
        setTimeout(() => div.remove(), 4000);
    }

    // Verificar se pode migrar
    podeMigrar() {
        if (!this.usuario) {
            this.mostrarMsg('Faça login primeiro!', 'error');
            return false;
        }
        return true;
    }

    // Migrar serviços
    async migrarServicos() {
        if (!this.podeMigrar()) return;

        const servicos = JSON.parse(localStorage.getItem('servicos')) || [];
        if (servicos.length === 0) {
            this.mostrarMsg('Nenhum serviço para migrar', 'info');
            return;
        }

        this.mostrarMsg(`Migrando ${servicos.length} serviços...`);

        for (let servico of servicos) {
            try {
                const response = await fetch(this.baseURL + '/servicos', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        nome: servico.nome,
                        categoria: servico.categoria,
                        descricao: servico.descricao,
                        valor: servico.valor,
                        status: servico.status,
                        foto: servico.foto || '',
                        usuario_id: this.usuario.id
                    })
                });

                if (!response.ok) throw new Error('Erro API');
            } catch (error) {
                console.error('Erro migrar serviço:', servico.nome, error);
            }
        }

        this.mostrarMsg(`✅ ${servicos.length} serviços migrados!`, 'success');
    }

    // Migrar clientes
    async migrarClientes() {
        if (!this.podeMigrar()) return;

        const clientes = JSON.parse(localStorage.getItem('clientes')) || [];
        if (clientes.length === 0) {
            this.mostrarMsg('Nenhum cliente para migrar', 'info');
            return;
        }

        this.mostrarMsg(`Migrando ${clientes.length} clientes...`);

        for (let cliente of clientes) {
            try {
                const response = await fetch(this.baseURL + '/clientes', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        nome: cliente.nome,
                        email: cliente.email || '',
                        telefone: cliente.telefone,
                        data_nascimento: cliente.dataNascimento || '',
                        observacoes: cliente.observacoes || '',
                        usuario_id: this.usuario.id
                    })
                });

                if (!response.ok) throw new Error('Erro API');
            } catch (error) {
                console.error('Erro migrar cliente:', cliente.nome, error);
            }
        }

        this.mostrarMsg(`✅ ${clientes.length} clientes migrados!`, 'success');
    }

    // Migrar TUDO
    async migrarTudo() {
        if (!this.podeMigrar()) return;

        if (!confirm('Migrar todos os dados para o banco?')) return;

        this.mostrarMsg('🚀 Iniciando migração completa...');

        await this.migrarServicos();
        await this.migrarClientes();

        this.mostrarMsg('🎉 Migração concluída!', 'success');
        
        // Atualizar a página para ver dados do banco
        setTimeout(() => {
            if (confirm('Migração concluída! Recarregar a página?')) {
                location.reload();
            }
        }, 2000);
    }

    // Ver quantos dados tem para migrar
    verificarDados() {
        const servicos = JSON.parse(localStorage.getItem('servicos')) || [];
        const clientes = JSON.parse(localStorage.getItem('clientes')) || [];
        
        const msg = `
            📊 Dados no localStorage:
            • Serviços: ${servicos.length}
            • Clientes: ${clientes.length}
        `;
        
        alert(msg);
    }
}

// =====================
// USO SIMPLES
// =====================

// Criar migrador global
const migrador = new MigradorDados();

// Adicionar botão de migração automaticamente
function adicionarBotaoMigracao() {
    // Não mostrar nas páginas de login/cadastro
    if (window.location.pathname.includes('index.html') || 
        window.location.pathname.includes('cadastro.html')) {
        return;
    }

    const botao = document.createElement('button');
    botao.innerHTML = '🚀 Migrar Dados';
    botao.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        padding: 12px 18px;
        background: #28a745;
        color: white;
        border: none;
        border-radius: 25px;
        cursor: pointer;
        font-weight: bold;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        z-index: 9999;
        font-size: 14px;
    `;

    botao.onclick = () => migrador.migrarTudo();
    document.body.appendChild(botao);

    // Também adicionar botão de verificação
    const btnVerificar = document.createElement('button');
    btnVerificar.innerHTML = '📊 Ver Dados';
    btnVerificar.style.cssText = `
        position: fixed;
        bottom: 70px;
        right: 20px;
        padding: 10px 15px;
        background: #17a2b8;
        color: white;
        border: none;
        border-radius: 20px;
        cursor: pointer;
        font-size: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
        z-index: 9999;
    `;

    btnVerificar.onclick = () => migrador.verificarDados();
    document.body.appendChild(btnVerificar);
}

// Iniciar quando página carregar
document.addEventListener('DOMContentLoaded', adicionarBotaoMigracao);

// Disponível no console também
console.log(`
💡 MIGRAÇÃO DE DADOS DISPONÍVEL

Comandos no console:
• migrador.migrarTudo()     - Migrar tudo
• migrador.verificarDados() - Ver dados locais

Ou use os botões no canto inferior direito!
`);