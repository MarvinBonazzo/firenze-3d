import * as T from 'three'
import { U } from './shader/comune'
// Solo due atmosfere. Il sole e la luna stanno nella stessa direzione: cosi' l'ombra precalcolata vale per entrambi.
const AZ = 236 * Math.PI / 180, EL = 41 * Math.PI / 180
U.uSole.value.set(Math.sin(AZ) * Math.cos(EL), Math.sin(EL), -Math.cos(AZ) * Math.cos(EL)).normalize()
const V = (a: number, b: number, c: number) => new T.Vector3(a, b, c)
const G = { sole: V(3.35, 2.72, 1.86), zen: V(.110, .280, .72), oriz: V(.60, .79, 1.02), basso: V(.20, .175, .145), velo: .000034, espo: .82 }
const N = { sole: V(.050, .064, .100), zen: V(.0075, .0155, .0490), oriz: V(.031, .041, .083), basso: V(.0150, .0142, .0170), velo: .000030, espo: 1.95 }
export class Atmosfera {
  t = 0; meta = 0
  vai(notte: boolean, subito = false) { this.meta = notte ? 1 : 0; if (subito) { this.t = this.meta; this.applica() } }
  aggiorna(dt: number) { if (this.t === this.meta) return; const v = dt / 4.5; this.t = this.meta > this.t ? Math.min(1, this.t + v) : Math.max(0, this.t - v); this.applica() }
  applica() {
    const s = this.t * this.t * (3 - 2 * this.t), m = (k: 'sole' | 'zen' | 'oriz' | 'basso') => V(0, 0, 0).lerpVectors(G[k], N[k], Math.pow(s, .55))
    U.uNotte.value = s; U.uSoleC.value.copy(m('sole')); U.uZen.value.copy(m('zen')); U.uOriz.value.copy(m('oriz')); U.uBasso.value.copy(m('basso'))
    // al centro della transizione l'orizzonte si scalda, come un tramonto veloce
    const c = 4 * s * (1 - s); U.uOriz.value.add(V(.34, .13, .02).multiplyScalar(c * .6)); U.uSoleC.value.multiply(V(1, 1 - .25 * c, 1 - .45 * c))
    U.uVelo.value = G.velo + (N.velo - G.velo) * s; U.uEspo.value = G.espo + (N.espo - G.espo) * s; U.uLumi.value = T.MathUtils.smoothstep(this.t, .38, .92)
  }
}
