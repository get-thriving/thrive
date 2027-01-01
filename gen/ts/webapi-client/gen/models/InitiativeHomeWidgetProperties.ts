/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
/**
 * The properties of an initiative home widget.
 *
 * The widget shows this one initiative in full, or nothing until one is chosen.
 *
 */
export type InitiativeHomeWidgetProperties = {
    kind: InitiativeHomeWidgetProperties.kind;
    initiative_ref_id?: (EntityId | null);
};
export namespace InitiativeHomeWidgetProperties {
    export enum kind {
        INITIATIVE = 'initiative',
    }
}

