#!/usr/bin/env python3
"""
Interface CLI Principal
Orquestrador de Logística e Transporte
"""

import typer
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from loguru import logger
import json

from config import settings
from orchestrator import LogisticsOrchestrator
from analyzer import DataAnalyzer

app = typer.Typer(help="Orquestrador de Logística e Transporte")
console = Console()


def setup_logging():
    """Configura logging"""
    logger.remove()  # Remove handler padrão
    logger.add(
        lambda msg: console.print(msg, end=""),
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level=settings.LOG_LEVEL
    )
    
    if settings.LOG_FILE:
        logger.add(
            settings.LOG_FILE,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}",
            level=settings.LOG_LEVEL,
            rotation="10 MB"
        )


@app.command()
def process(
    transporte: Optional[Path] = typer.Option(None, "--transporte", "-t", help="Caminho para planilha de transporte"),
    veiculos: Optional[Path] = typer.Option(None, "--veiculos", "-v", help="Caminho para planilha de veículos"),
    entregas: Optional[Path] = typer.Option(None, "--entregas", "-e", help="Caminho para planilha de entregas"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Diretório de saída"),
    visualizations: bool = typer.Option(True, "--visualizations/--no-visualizations", help="Gerar visualizações"),
    report: bool = typer.Option(True, "--report/--no-report", help="Gerar relatório")
):
    """Processa dados de transporte, veículos e entregas"""
    setup_logging()
    
    console.print(Panel.fit("🚚 Orquestrador de Logística e Transporte", style="bold blue"))
    
    # Valida configurações
    is_valid, errors = settings.validate()
    if not is_valid:
        console.print("[red]⚠️  Avisos de configuração:[/red]")
        for error in errors:
            console.print(f"  • {error}")
        console.print("\n[yellow]Algumas funcionalidades podem não funcionar corretamente.[/yellow]\n")
    
    # Inicializa componentes
    with console.status("[bold green]Inicializando sistema..."):
        orchestrator = LogisticsOrchestrator()
        analyzer = DataAnalyzer(
            output_dir=output or settings.OUTPUT_DIR,
            reports_dir=settings.REPORTS_DIR
        )
    
    # Carrega dados
    console.print("\n[bold]📂 Carregando dados...[/bold]")
    
    data_loader = orchestrator.data_loader
    
    if transporte:
        data_loader.load_transport_data(transporte)
    if veiculos:
        data_loader.load_vehicles_data(veiculos)
    if entregas:
        data_loader.load_deliveries_data(entregas)
    
    # Processa tudo
    console.print("\n[bold]⚙️  Processando dados...[/bold]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Processando...", total=None)
        results = orchestrator.process_all()
        progress.update(task, completed=True)
    
    # Exibe resultados
    console.print("\n[bold green]✅ Processamento concluído![/bold green]\n")
    
    # Tabela de resumo
    table = Table(title="Resumo do Processamento")
    table.add_column("Métrica", style="cyan")
    table.add_column("Valor", style="magenta")
    
    data_summary = results.get('data_summary', {})
    table.add_row("Rotas Processadas", str(results.get('transport_results', {}).get('processadas', 0)))
    table.add_row("Veículos Processados", str(results.get('vehicles_results', {}).get('processados', 0)))
    table.add_row("Erros", str(
        results.get('transport_results', {}).get('erros', 0) +
        results.get('vehicles_results', {}).get('erros', 0)
    ))
    
    console.print(table)
    
    # Gera visualizações
    if visualizations and settings.ENABLE_VISUALIZATIONS:
        console.print("\n[bold]📊 Gerando visualizações...[/bold]")
        transport_results = results.get('transport_results', {}).get('results', [])
        vehicles_results = results.get('vehicles_results', {}).get('results', [])
        benchmarks = results.get('benchmarks', {}).get('benchmarks', {})
        
        files = analyzer.generate_visualizations(
            transport_results=transport_results,
            vehicles_results=vehicles_results,
            benchmarks=benchmarks
        )
        
        if files:
            console.print(f"[green]✓ Geradas {len(files)} visualizações[/green]")
            for file in files:
                console.print(f"  • {file}")
    
    # Gera relatório
    if report:
        console.print("\n[bold]📄 Gerando relatório...[/bold]")
        report_text = analyzer.generate_summary_report(
            results,
            output_file=settings.REPORTS_DIR / f"relatorio_{results.get('benchmarks', {}).get('timestamp', 'unknown').replace(':', '-')}.txt"
        )
        console.print("[green]✓ Relatório gerado[/green]")
    
    # Salva resultados JSON
    json_file = (output or settings.OUTPUT_DIR) / "results.json"
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    console.print(f"\n[green]✓ Resultados salvos em: {json_file}[/green]")


@app.command()
def test_google_maps(
    origem: str = typer.Argument(..., help="Endereço de origem"),
    destino: str = typer.Argument(..., help="Endereço de destino")
):
    """Testa integração com Google Maps"""
    setup_logging()
    
    if not settings.GOOGLE_MAPS_API_KEY:
        console.print("[red]❌ GOOGLE_MAPS_API_KEY não configurada[/red]")
        raise typer.Exit(1)
    
    from google_maps_client import GoogleMapsClient
    
    console.print(f"[bold]🗺️  Calculando rota: {origem} → {destino}[/bold]\n")
    
    client = GoogleMapsClient(settings.GOOGLE_MAPS_API_KEY)
    result = client.calculate_distance(origem, destino)
    
    if result.get('success'):
        table = Table(title="Resultado da Rota")
        table.add_column("Métrica", style="cyan")
        table.add_column("Valor", style="magenta")
        
        table.add_row("Origem", result.get('start_address', origem))
        table.add_row("Destino", result.get('end_address', destino))
        table.add_row("Distância", f"{result.get('distance_km', 0):.2f} km")
        table.add_row("Duração", result.get('duration_text', 'N/A'))
        
        console.print(table)
    else:
        console.print(f"[red]❌ Erro: {result.get('error', 'Desconhecido')}[/red]")


@app.command()
def test_fipe(
    marca: str = typer.Argument(..., help="Marca do veículo"),
    modelo: str = typer.Argument(..., help="Modelo do veículo"),
    ano: Optional[int] = typer.Option(None, "--ano", "-a", help="Ano do veículo"),
    tipo: str = typer.Option("carros", "--tipo", "-t", help="Tipo: carros, motos, caminhoes")
):
    """Testa integração com API FIPE"""
    setup_logging()
    
    from fipe_client import FIPEClient
    
    console.print(f"[bold]🚗 Consultando FIPE: {marca} {modelo}[/bold]\n")
    
    client = FIPEClient()
    result = client.search_vehicle(marca, modelo, ano, tipo)
    
    if result.get('success'):
        table = Table(title="Dados FIPE")
        table.add_column("Campo", style="cyan")
        table.add_column("Valor", style="magenta")
        
        table.add_row("Marca", result.get('marca', 'N/A'))
        table.add_row("Modelo", result.get('modelo', 'N/A'))
        table.add_row("Ano", result.get('ano', 'N/A'))
        
        preco = result.get('preco_fipe', {})
        if preco:
            table.add_row("Valor FIPE", preco.get('valor', 'N/A'))
            table.add_row("Combustível", preco.get('combustivel', 'N/A'))
        
        console.print(table)
    else:
        console.print(f"[red]❌ Erro: {result.get('error', 'Desconhecido')}[/red]")


@app.command()
def test_ai(
    provider: str = typer.Option("openai", "--provider", "-p", help="Provedor: openai, anthropic, gemini, ollama"),
    query: str = typer.Argument(..., help="Consulta para a IA")
):
    """Testa integração com IA"""
    setup_logging()
    
    from ai_analyzer import AIAnalyzer
    
    console.print(f"[bold]🤖 Testando IA: {provider}[/bold]\n")
    
    try:
        analyzer = AIAnalyzer(
            provider=provider,
            openai_api_key=settings.OPENAI_API_KEY,
            openai_model=settings.OPENAI_MODEL,
            anthropic_api_key=settings.ANTHROPIC_API_KEY,
            anthropic_model=settings.ANTHROPIC_MODEL,
            gemini_api_key=settings.GEMINI_API_KEY,
            gemini_model=settings.GEMINI_MODEL,
            ollama_base_url=settings.OLLAMA_BASE_URL,
            ollama_model=settings.OLLAMA_MODEL
        )
        
        if not analyzer.provider_instance:
            console.print("[red]❌ Provedor de IA não configurado[/red]")
            console.print("\nConfigure no .env:")
            if provider == 'openai':
                console.print("  OPENAI_API_KEY=sua_chave")
                console.print(f"  OPENAI_MODEL={settings.OPENAI_MODEL}")
            elif provider == 'anthropic':
                console.print("  ANTHROPIC_API_KEY=sua_chave")
                console.print(f"  ANTHROPIC_MODEL={settings.ANTHROPIC_MODEL}")
            elif provider == 'gemini':
                console.print("  GEMINI_API_KEY=sua_chave")
                console.print(f"  GEMINI_MODEL={settings.GEMINI_MODEL}")
            elif provider == 'ollama':
                console.print("  OLLAMA_BASE_URL=http://localhost:11434")
            raise typer.Exit(1)
        
        result = analyzer.provider_instance.analyze(query)
        
        if result.get('success'):
            console.print(f"[green]✅ Resposta de {result['provider']} ({result.get('model', 'N/A')}):[/green]\n")
            console.print(result.get('result', {}))
        else:
            console.print(f"[red]❌ Erro: {result.get('error', 'Desconhecido')}[/red]")
    
    except ImportError as e:
        console.print(f"[red]❌ Biblioteca não instalada: {e}[/red]")
        lib_map = {
            'openai': 'openai',
            'anthropic': 'anthropic',
            'gemini': 'google-generativeai',
            'ollama': 'requests'
        }
        lib = lib_map.get(provider, 'requests')
        console.print(f"\nInstale: pip install {lib}")


@app.command()
def analyze_benchmark(
    tipo: str = typer.Argument(..., help="Tipo de análise: custo, distancia, veiculo, rota, otimizacao, comparacao, tendencia, recomendacao, completa, estrategia"),
    transporte: Optional[Path] = typer.Option(None, "--transporte", "-t", help="Caminho para planilha de transporte"),
    veiculos: Optional[Path] = typer.Option(None, "--veiculos", "-v", help="Caminho para planilha de veículos"),
    custom_query: Optional[str] = typer.Option(None, "--query", "-q", help="Query customizada para análise com IA"),
    framework: str = typer.Option("auto", "--framework", "-f", help="Framework a usar: auto, crewai, langchain, direct, parallel")
):
    """Analisa benchmarks de forma inteligente"""
    setup_logging()
    
    console.print(Panel.fit(f"📊 Análise de Benchmarks: {tipo}", style="bold green"))
    
    from orchestrator import LogisticsOrchestrator
    
    orchestrator = LogisticsOrchestrator()
    
    # Carrega dados
    if transporte:
        transport_df = orchestrator.data_loader.load_transport_data(transporte)
    else:
        transport_df = orchestrator.data_loader.load_transport_data()
    
    if veiculos:
        vehicles_df = orchestrator.data_loader.load_vehicles_data(veiculos)
    else:
        vehicles_df = orchestrator.data_loader.load_vehicles_data()
    
    # Processa
    transport_results = {}
    if not transport_df.empty:
        transport_results = orchestrator.process_transport_data(transport_df)
    
    vehicles_results = {}
    if not vehicles_df.empty:
        vehicles_results = orchestrator.analyze_vehicles(vehicles_df)
    
    # Gera análise inteligente (orquestrador escolhe o melhor framework automaticamente)
    benchmarks = orchestrator.generate_benchmarks(
        transport_results,
        vehicles_results,
        analysis_type=tipo,
        custom_query=custom_query
    )
    
    # Exibe resultados
    intelligent_analysis = benchmarks.get('intelligent_analysis', {})
    framework_info = benchmarks.get('framework_info', {})
    
    if intelligent_analysis.get('success'):
        framework_used = intelligent_analysis.get('framework_used', 'direct')
        framework_reason = intelligent_analysis.get('framework_reason', '')
        
        console.print(f"\n[green]✅ Análise concluída![/green]")
        console.print(f"[cyan]Framework usado: {framework_used.upper()}[/cyan]")
        if framework_reason:
            console.print(f"[dim]{framework_reason}[/dim]\n")
        
        # Formata e exibe resultados
        from rich.json import JSON
        
        # Remove metadados do framework para exibição mais limpa
        display_data = {k: v for k, v in intelligent_analysis.items() 
                       if k not in ['framework_used', 'framework_reason']}
        console.print(JSON.from_data(display_data, indent=2))
    elif intelligent_analysis:
        console.print(f"[yellow]⚠️  Análise: {intelligent_analysis.get('error', 'Desconhecido')}[/yellow]")


@app.command()
def compare_frameworks(
    tipo: str = typer.Argument(..., help="Tipo de análise para comparar"),
    transporte: Optional[Path] = typer.Option(None, "--transporte", "-t", help="Caminho para planilha de transporte"),
    veiculos: Optional[Path] = typer.Option(None, "--veiculos", "-v", help="Caminho para planilha de veículos")
):
    """Compara performance de diferentes frameworks para uma análise"""
    setup_logging()
    
    console.print(Panel.fit("🔬 Comparação de Frameworks", style="bold magenta"))
    
    from orchestrator import LogisticsOrchestrator
    
    orchestrator = LogisticsOrchestrator()
    
    # Carrega dados
    if transporte:
        transport_df = orchestrator.data_loader.load_transport_data(transporte)
    else:
        transport_df = orchestrator.data_loader.load_transport_data()
    
    if veiculos:
        vehicles_df = orchestrator.data_loader.load_vehicles_data(veiculos)
    else:
        vehicles_df = orchestrator.data_loader.load_vehicles_data()
    
    # Processa
    transport_results = {}
    if not transport_df.empty:
        transport_results = orchestrator.process_transport_data(transport_df)
    
    vehicles_results = {}
    if not vehicles_df.empty:
        vehicles_results = orchestrator.analyze_vehicles(vehicles_df)
    
    # Prepara dados
    data_for_analysis = {
        'transport_results': transport_results,
        'vehicles_results': vehicles_results,
        'benchmarks': {}
    }
    
    # Compara frameworks
    console.print(f"\n[bold]Testando frameworks para análise: {tipo}[/bold]\n")
    
    comparison = orchestrator.framework_orchestrator.compare_frameworks(
        request_type=tipo,
        data=data_for_analysis
    )
    
    if comparison.get('success'):
        comp_data = comparison.get('comparison', {})
        
        # Tabela de comparação
        from rich.table import Table
        table = Table(title="Comparação de Frameworks")
        table.add_column("Framework", style="cyan")
        table.add_column("Tempo (s)", style="magenta")
        table.add_column("Status", style="green")
        
        for framework in comp_data.get('frameworks_tested', []):
            timing = comp_data.get('timings', {}).get(framework, 0)
            success = comp_data.get('results', {}).get(framework, {}).get('success', False)
            status = "✅ Sucesso" if success else "❌ Erro"
            
            table.add_row(
                framework.upper(),
                f"{timing:.2f}",
                status
            )
        
        console.print(table)
        
        # Recomendação
        best = comp_data.get('best_framework', 'direct')
        recommendation = comp_data.get('recommendation', '')
        
        console.print(f"\n[bold green]💡 Recomendação:[/bold green]")
        console.print(f"[green]{recommendation}[/green]")
    else:
        console.print(f"[red]❌ Erro na comparação: {comparison.get('error', 'Desconhecido')}[/red]")


@app.command()
def test_antt(
    distancia: float = typer.Argument(..., help="Distância em km"),
    veiculo: str = typer.Option("truck", "--veiculo", "-v", help="Tipo de veículo"),
    carga: str = typer.Option("geral", "--carga", "-c", help="Tipo de carga")
):
    """Testa calculadora ANTT"""
    setup_logging()
    
    from antt_calculator import ANTTCalculator
    
    console.print(f"[bold]💰 Calculando custo ANTT: {distancia} km[/bold]\n")
    
    calculator = ANTTCalculator()
    result = calculator.calculate_cost(distancia, veiculo, carga)
    
    if result.get('success'):
        table = Table(title="Cálculo ANTT")
        table.add_column("Campo", style="cyan")
        table.add_column("Valor", style="magenta")
        
        table.add_row("Distância", f"{result.get('distance_km', 0):.2f} km")
        table.add_row("Tipo Veículo", result.get('tipo_veiculo', 'N/A'))
        table.add_row("Custo por km", f"R$ {result.get('custo_ajustado_km', 0):.2f}")
        table.add_row("Custo Total", f"R$ {result.get('custo_total', 0):.2f}")
        table.add_row("Sobrecarga", "Sim" if result.get('sobrecarga') else "Não")
        
        # Mostra piso ANTT se disponível
        if 'piso_antt' in result:
            piso = result['piso_antt']
            table.add_row("Piso ANTT", f"R$ {piso.get('piso_minimo', 0):.2f}")
        
        console.print(table)
    else:
        console.print(f"[red]❌ Erro: {result.get('error', 'Desconhecido')}[/red]")


@app.command()
def analisar_frete(
    origem: str = typer.Argument(..., help="Cidade/UF de origem (ex: Limeira SP)"),
    destino: str = typer.Argument(..., help="Cidade/UF de destino (ex: Goiânia GO)"),
    veiculo: str = typer.Option("carreta", "--veiculo", "-v", help="Tipo de veículo"),
    preco: Optional[float] = typer.Option(None, "--preco", "-p", help="Preço oferecido pelo cliente"),
    retorno: bool = typer.Option(False, "--retorno/--sem-retorno", help="Tem retorno garantido"),
    distancia: Optional[float] = typer.Option(None, "--distancia", "-d", help="Distância em km (calcula via Google Maps se não fornecido)")
):
    """Analisa viabilidade de um frete individual"""
    setup_logging()
    
    from analise_viabilidade import AnaliseViabilidade
    from orchestrator import LogisticsOrchestrator
    
    console.print(Panel.fit("🔍 Análise de Viabilidade de Frete", style="bold green"))
    console.print(f"\n[bold]Origem:[/bold] {origem}")
    console.print(f"[bold]Destino:[/bold] {destino}")
    console.print(f"[bold]Veículo:[/bold] {veiculo}")
    if preco:
        console.print(f"[bold]Preço oferecido:[/bold] R$ {preco:,.2f}")
    console.print()
    
    # Inicializa componentes
    analisador = AnaliseViabilidade()
    orchestrator = LogisticsOrchestrator()
    google_maps = orchestrator.google_maps
    
    # Analisa
    resultado = analisador.analisar_frete(
        origem=origem,
        destino=destino,
        distancia_km=distancia,
        tipo_veiculo=veiculo,
        preco_oferecido=preco,
        tem_retorno_garantido=retorno,
        google_maps_client=google_maps
    )
    
    if resultado.get('success'):
        # Mostra resposta formatada
        console.print(Panel(resultado['resposta_formatada'], title="Resultado", border_style="cyan"))
        
        # Tabela detalhada
        table = Table(title="Detalhes da Análise")
        table.add_column("Item", style="cyan")
        table.add_column("Valor", style="magenta")
        
        table.add_row("Distância", f"{resultado['distancia_km']:.2f} km")
        table.add_row("Custo Operacional", f"R$ {resultado['custo_operacional']:,.2f}")
        table.add_row("Piso ANTT", f"R$ {resultado['piso_antt']:,.2f}")
        
        if resultado.get('preco_oferecido'):
            table.add_row("Preço Oferecido", f"R$ {resultado['preco_oferecido']:,.2f}")
            if resultado.get('margem_percentual') is not None:
                table.add_row("Margem", f"{resultado['margem_percentual']:.2f}%")
            if resultado.get('diferenca') is not None:
                cor = "red" if resultado['diferenca'] < 0 else "green"
                table.add_row("Diferença", f"[{cor}]R$ {resultado['diferenca']:,.2f}[/{cor}]")
        
        decisao = resultado['decisao']
        emoji = decisao['emoji']
        table.add_row("Decisão", f"{emoji} {decisao['texto']}")
        
        console.print("\n")
        console.print(table)
        
        # Preços sugeridos
        if not preco or preco < resultado['precos_sugeridos']['preco_minimo']:
            console.print("\n[bold]💡 Preços Sugeridos:[/bold]")
            precos = resultado['precos_sugeridos']
            console.print(f"  Mínimo (15% margem): R$ {precos['preco_minimo']:,.2f}")
            console.print(f"  Ideal (25% margem): R$ {precos['preco_ideal']:,.2f}")
            console.print(f"  Premium (35% margem): R$ {precos['preco_premium']:,.2f}")
    else:
        console.print(f"[red]❌ Erro: {resultado.get('error', 'Desconhecido')}[/red]")


if __name__ == "__main__":
    app()
